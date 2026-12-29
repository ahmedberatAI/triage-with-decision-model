// Karar motoru: llama.cpp C API uzerinde ince bir katman (metin uretimi yok, ornekleme yok).
//  * sabit onek (sistem istemi + ortam tanimi + saha sozlesmesi) dizi 0'da BIR KEZ islenir ve saklanir;
//  * her kararda yalnizca iz ozeti islenir (onekin devami, dizi 1);
//  * sorular ozetin devami olarak ayri diziler halinde islenir, yalnizca son belirtecin logitleri okunur.
// Dikkat kipi "suffix_nc": durum (onek+ozet) nedensel, soru blogu cift yonlu. Bu, OpenChoice v2 Compact'in
// uyarlandigi kiptir; onek onbellegi bu kipte sonucu degistirmez.
// yari = 1: 4/6 bitlik matrisler yuklenirken bellekte FP16'ya acilir (dosya degismez). Volta'da FP16 carpma tensor
// cekirdeklerini kullandigi icin daha hizlidir; bedeli bellektir. Sozluk ve cikis matrisleri 8 bit kalir.
// ek: egitilmis ek agirlik (S1; ek_gguf.py ciktisi). Yukleme sirasinda W + B*A olarak matrise eklenir; karar basina islem artmaz.
#include "llama.h"
#include "ggml-backend.h"
#include "ggml.h"
#include "gguf.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <memory>
#include <set>
#include <string>
#include <thread>
#include <vector>
#pragma GCC diagnostic ignored "-Wdeprecated-declarations"
namespace {
using clk = std::chrono::steady_clock;
double ms(clk::time_point a, clk::time_point b) { return std::chrono::duration<double, std::milli>(b - a).count(); }
int g_verbose = 0;
void quiet(ggml_log_level lvl, const char * t, void *) { if (g_verbose || lvl == GGML_LOG_LEVEL_ERROR) fputs(t, stderr); }
struct K {
    llama_model * model = nullptr; llama_context * ctx = nullptr; llama_batch batch{};
    int vocab = 0, n_ctx = 0, n_ubatch = 0, n_seq = 0, n_prefix = 0;
    ~K() { if (batch.token) llama_batch_free(batch); if (ctx) llama_free(ctx); if (model) llama_model_free(model); }
};
struct Kaynak { gguf_context * g = nullptr; FILE * f = nullptr; size_t taban = 0; int threads = 4; bool hata = false; std::set<int64_t> konan; std::vector<uint8_t> ham; std::vector<ggml_fp16_t> yari;
    gguf_context * eg = nullptr; ggml_context * ec = nullptr; int eklenen = 0; };
void tensor_doldur(ggml_tensor * t, void * ud) {
    auto & k = *static_cast<Kaynak *>(ud);
    const int64_t id = gguf_find_tensor(k.g, ggml_get_name(t));
    if (id < 0) { fprintf(stderr, "tensor yok: %s\n", ggml_get_name(t)); k.hata = true; return; }
    k.konan.insert(id);
    const ggml_type ty = gguf_get_tensor_type(k.g, id);
    const size_t n = gguf_get_tensor_size(k.g, id);
    k.ham.resize(n);
    if (fseeko(k.f, off_t(k.taban + gguf_get_tensor_offset(k.g, id)), SEEK_SET) || fread(k.ham.data(), 1, n, k.f) != n) { k.hata = true; return; }
    if (ty == t->type) {
        if (ggml_nbytes(t) != n) { k.hata = true; return; }
        ggml_backend_tensor_set(t, k.ham.data(), 0, n);
        return;
    }
    const auto to_float = ggml_get_type_traits(ty)->to_float;
    const int64_t en = t->ne[0], satir = ggml_nelements(t) / en;
    const size_t sb = ggml_row_size(ty, en);
    if (t->type != GGML_TYPE_F16 || !to_float || sb * satir != n) { fprintf(stderr, "tur uyusmazligi: %s\n", ggml_get_name(t)); k.hata = true; return; }
    const float * A = nullptr, * B = nullptr; int64_t rk = 0;
    if (k.ec) {
        ggml_tensor * a = ggml_get_tensor(k.ec, (std::string(ggml_get_name(t)) + ".A").c_str()), * b = ggml_get_tensor(k.ec, (std::string(ggml_get_name(t)) + ".B").c_str());
        if (a && b) {
            rk = a->ne[1];
            if (a->type != GGML_TYPE_F32 || b->type != GGML_TYPE_F32 || a->ne[0] != en || b->ne[0] != rk || b->ne[1] != satir) { fprintf(stderr, "ek agirlik uyusmuyor: %s\n", ggml_get_name(t)); k.hata = true; return; }
            A = static_cast<const float *>(a->data); B = static_cast<const float *>(b->data); ++k.eklenen;
        }
    }
    k.yari.resize(size_t(en * satir));
    std::vector<std::thread> th;
    for (int w = 0; w < k.threads; ++w) th.emplace_back([&, w] {
        std::vector<float> tmp(en);
        for (int64_t r = satir * w / k.threads; r < satir * (w + 1) / k.threads; ++r) {
            to_float(k.ham.data() + r * sb, tmp.data(), en);
            float * y = tmp.data();
            for (int64_t j = 0; j < rk; ++j) { const float c = B[r * rk + j], * a = A + j * en; for (int64_t x = 0; x < en; ++x) y[x] += c * a[x]; }
            ggml_fp32_to_fp16_row(tmp.data(), k.yari.data() + r * en, en);
        }
    });
    for (auto & x : th) x.join();
    ggml_backend_tensor_set(t, k.yari.data(), 0, k.yari.size() * sizeof(ggml_fp16_t));
}
llama_model * yari_yukle(const char * path, const char * ek, const llama_model_params & mp, int threads) {
    Kaynak k; k.threads = std::max(threads, 1);
    if (ek && *ek) {
        gguf_init_params ep{}; ep.no_alloc = false; ep.ctx = &k.ec;
        k.eg = gguf_init_from_file(ek, ep);
        if (!k.eg || !k.ec) { fprintf(stderr, "ek agirlik dosyasi acilamadi: %s\n", ek); return nullptr; }
    }
    gguf_init_params ip{}; ip.no_alloc = true; ip.ctx = nullptr;
    gguf_context * hedef = gguf_init_from_file(path, ip);
    k.g = gguf_init_from_file(path, ip); k.f = fopen(path, "rb");
    llama_model * m = nullptr;
    if (hedef && k.g && k.f) {
        k.taban = gguf_get_data_offset(k.g);
        for (int64_t i = 0; i < gguf_get_n_tensors(k.g); ++i) {
            const ggml_type ty = gguf_get_tensor_type(k.g, i);
            const std::string ad = gguf_get_tensor_name(k.g, i);
            if (ggml_is_quantized(ty) && ad != "token_embd.weight" && ad != "output.weight") gguf_set_tensor_type(hedef, ad.c_str(), GGML_TYPE_F16);
        }
        m = llama_model_init_from_user(hedef, tensor_doldur, &k, mp);
        // Model ile dosya bire bir ortusmeli: eksik ya da fazla tensor varsa yukleme reddedilir.
        if (m && int64_t(k.konan.size()) != gguf_get_n_tensors(k.g)) {
            fprintf(stderr, "dosyadaki %lld tensorden %zu tanesi kullanildi\n", (long long) gguf_get_n_tensors(k.g), k.konan.size());
            k.hata = true;
        }
        if (m && k.eg && 2 * int64_t(k.eklenen) != gguf_get_n_tensors(k.eg)) {
            fprintf(stderr, "ek dosyasindaki %lld tensorden %d tanesi kullanildi\n", (long long) gguf_get_n_tensors(k.eg), 2 * k.eklenen);
            k.hata = true;
        }
        if (m && k.hata) { llama_model_free(m); m = nullptr; }
    }
    if (k.f) fclose(k.f);
    if (k.g) gguf_free(k.g);
    if (hedef) gguf_free(hedef);
    if (k.eg) gguf_free(k.eg);
    if (k.ec) ggml_free(k.ec);
    return m;
}
void put(llama_batch & b, llama_token tok, int pos, int seq, bool out) {
    const int i = b.n_tokens++;
    b.token[i] = tok; b.pos[i] = pos; b.n_seq_id[i] = 1; b.seq_id[i][0] = seq; b.logits[i] = out;
}
int run_causal(K & k, const int32_t * t, int n, int pos, int seq) {
    llama_set_causal_attn(k.ctx, true);
    for (int s = 0; s < n; s += k.n_ubatch) {
        k.batch.n_tokens = 0;
        for (int i = s; i < std::min(n, s + k.n_ubatch); ++i) put(k.batch, t[i], pos + i, seq, false);
        if (int r = llama_decode(k.ctx, k.batch)) return r;
    }
    return 0;
}
}
extern "C" {
void * kk_open(const char * path, const char * ek, int ngl, int n_ctx, int n_ubatch, int n_seq, int threads, int verbose, int yari) {
    if (ek && *ek && !yari) { fprintf(stderr, "ek agirlik yalnizca KK_YARI=1 ile kullanilir\n"); return nullptr; }
    g_verbose = verbose;
    llama_log_set(quiet, nullptr); ggml_log_set(quiet, nullptr);
    llama_backend_init();
    auto k = std::make_unique<K>();
    auto mp = llama_model_default_params(); mp.n_gpu_layers = ngl;
    k->model = yari ? yari_yukle(path, ek, mp, 8) : llama_model_load_from_file(path, mp);
    if (!k->model) return nullptr;
    k->vocab = llama_vocab_n_tokens(llama_model_get_vocab(k->model));
    auto cp = llama_context_default_params();
    cp.n_ctx = n_ctx; cp.n_batch = n_ctx; cp.n_ubatch = n_ubatch; cp.n_seq_max = n_seq; cp.kv_unified = true;
    cp.n_threads = cp.n_threads_batch = threads; cp.offload_kqv = cp.op_offload = ngl > 0; cp.no_perf = true;
    k->ctx = llama_init_from_model(k->model, cp);
    if (!k->ctx) return nullptr;
    k->n_ctx = n_ctx; k->n_ubatch = n_ubatch; k->n_seq = n_seq; k->batch = llama_batch_init(n_ctx, 0, 1);
    return k.release();
}
void kk_close(void * h) { delete static_cast<K *>(h); }
int kk_vocab(void * h) { return static_cast<K *>(h)->vocab; }
int kk_meta(void * h, const char * key, char * out, int cap) { return llama_model_meta_val_str(static_cast<K *>(h)->model, key, out, cap); }
int kk_tokenize(void * h, const char * text, int len, int32_t * out, int cap) {
    return llama_tokenize(llama_model_get_vocab(static_cast<K *>(h)->model), text, len, out, cap, false, true);
}
int kk_piece(void * h, int tok, char * out, int cap) { return llama_token_to_piece(llama_model_get_vocab(static_cast<K *>(h)->model), tok, out, cap, 0, true); }
// Sabit onek: bellek temizlenir, onek dizi 0'a yazilir. Donus: 0 ya da llama_decode hatasi.
int kk_prefix(void * h, const int32_t * t, int n, double * t_ms) {
    auto & k = *static_cast<K *>(h);
    if (n <= 0 || n >= k.n_ctx) return -100;
    llama_memory_clear(llama_get_memory(k.ctx), true);
    const auto a = clk::now();
    if (int r = run_causal(k, t, n, 0, 0)) return r;
    llama_synchronize(k.ctx);
    if (t_ms) *t_ms = ms(a, clk::now());
    k.n_prefix = n;
    return 0;
}
// Tek karar. suf: arka arkaya soru belirtecleri; ans: soru basina cevap belirtecleri (n_ans her soruda ayni).
// nedensel_soru = 0 -> suffix_nc. out: nq*n_ans logit, logz: nq (tum sozluk uzerinden log-toplam). t_ms[3]: ozet, sorular, toplam.
int kk_decide(void * h, const int32_t * summ, int ns, const int32_t * suf, const int32_t * len, int nq,
              const int32_t * ans, int n_ans, int nedensel_soru, float * out, float * logz, double * t_ms) {
    auto & k = *static_cast<K *>(h);
    if (ns < 0 || nq <= 0 || nq + 2 > k.n_seq || !k.n_prefix) return -100;
    auto mem = llama_get_memory(k.ctx);
    int tot = 0; for (int q = 0; q < nq; ++q) tot += len[q];
    if (k.n_prefix + ns + tot > k.n_ctx) return -106;
    if (!nedensel_soru && *std::max_element(len, len + nq) > k.n_ubatch) return -110;
    const auto t0 = clk::now();
    for (int s = 1; s < k.n_seq; ++s) llama_memory_seq_rm(mem, s, -1, -1);
    int base = 0;
    if (ns > 0) {
        llama_memory_seq_cp(mem, 0, 1, -1, -1); base = 1;
        if (int r = run_causal(k, summ, ns, k.n_prefix, 1)) return r;
        if (t_ms) llama_synchronize(k.ctx);
    }
    const auto t1 = clk::now();
    const int pos = k.n_prefix + ns;
    for (int q = 0; q < nq; ++q) llama_memory_seq_cp(mem, base, 2 + q, -1, -1);
    llama_set_causal_attn(k.ctx, nedensel_soru != 0);
    // Sorulari partilere bol. Nedensel kip: hepsi birlikte. suffix_nc: her dizi tek parcada islenmeli; esit uzunluktaki
    // sorular ayni partiye konur (llama.cpp'deki yerel ek bunlari tek ubatch'te isler, sonuc ayri ayri islemekle aynidir).
    std::vector<int> bas(nq), sira(nq);
    for (int q = 0, off = 0; q < nq; ++q) { bas[q] = off; off += len[q]; sira[q] = q; }
    if (!nedensel_soru) std::stable_sort(sira.begin(), sira.end(), [&](int a, int b) { return len[a] < len[b]; });
    std::vector<int> tip;
    for (int i = 0; i < nq;) {
        k.batch.n_tokens = 0; tip.clear();
        const int first = i;
        while (i < nq && k.batch.n_tokens + len[sira[i]] <= (nedensel_soru ? k.n_ctx : k.n_ubatch) &&
               (nedensel_soru || len[sira[i]] == len[sira[first]])) {
            const int q = sira[i++];
            for (int j = 0; j < len[q]; ++j) put(k.batch, suf[bas[q] + j], pos + j, 2 + q, j + 1 == len[q]);
            tip.push_back(k.batch.n_tokens - 1);
        }
        if (int r = llama_decode(k.ctx, k.batch)) return r;
        for (int j = first; j < i; ++j) {
            const int q = sira[j];
            const float * lg = llama_get_logits_ith(k.ctx, tip[j - first]);
            if (!lg) return -101;
            for (int a = 0; a < n_ans; ++a) out[q * n_ans + a] = lg[ans[q * n_ans + a]];
            if (logz) {
                float mx = -INFINITY; for (int v = 0; v < k.vocab; ++v) mx = std::max(mx, lg[v]);
                double z = 0; for (int v = 0; v < k.vocab; ++v) z += std::exp(double(lg[v]) - mx);
                logz[q] = float(mx + std::log(z));
            }
        }
    }
    const auto t2 = clk::now();
    if (t_ms) { t_ms[0] = ms(t0, t1); t_ms[1] = ms(t1, t2); t_ms[2] = ms(t0, t2); }
    return 0;
}
}
