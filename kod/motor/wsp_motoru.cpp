// WSP tezgahi: karar_motoru.cpp ile ayni karar yolu + (1) secilen ara degerlerin son belirtecteki okunmasi,
// (2) bellekteki agirliklara rank-1 ekleme (W += s * u v^T), (3) ozgun agirliklara donus. Egitim ve gradyan yok; dosya degismez.
#include "karar_motoru.cpp"
#include <map>
LLAMA_API const std::vector<std::pair<std::string, struct ggml_tensor *>> & llama_internal_get_tensor_map(const struct llama_model * model);
namespace {
struct Tezgah { bool acik = false; std::set<std::string> ister; std::map<std::string, std::vector<float>> son; std::map<std::string, std::vector<uint8_t>> yedek; } g_t;
bool yakala(ggml_tensor * t, bool sor, void *) {
    if (!g_t.acik) return sor ? false : true;
    const bool e = g_t.ister.count(t->name) > 0;
    if (sor) return e;
    if (e && t->type == GGML_TYPE_F32) {
        const int64_t en = t->ne[0], n = ggml_nelements(t) / en;
        auto & v = g_t.son[t->name]; v.resize(size_t(en));
        ggml_backend_tensor_get(t, v.data(), size_t(n - 1) * en * sizeof(float), en * sizeof(float));
    }
    return true;
}
ggml_tensor * bul(K & k, const char * ad) {
    for (const auto & p : llama_internal_get_tensor_map(k.model)) if (p.first == ad) return p.second;
    return nullptr;
}
}
extern "C" {
void * wk_open(const char * path, int ngl, int n_ctx, int n_ubatch, int n_seq, int threads, int verbose) {
    g_verbose = verbose; llama_log_set(quiet, nullptr); ggml_log_set(quiet, nullptr); llama_backend_init();
    auto k = std::make_unique<K>();
    auto mp = llama_model_default_params(); mp.n_gpu_layers = ngl;
    k->model = yari_yukle(path, mp, 8);
    if (!k->model) return nullptr;
    k->vocab = llama_vocab_n_tokens(llama_model_get_vocab(k->model));
    auto cp = llama_context_default_params();
    cp.n_ctx = n_ctx; cp.n_batch = n_ctx; cp.n_ubatch = n_ubatch; cp.n_seq_max = n_seq; cp.kv_unified = true;
    cp.n_threads = cp.n_threads_batch = threads; cp.offload_kqv = cp.op_offload = ngl > 0; cp.no_perf = true;
    cp.cb_eval = yakala;
    k->ctx = llama_init_from_model(k->model, cp);
    if (!k->ctx) return nullptr;
    k->n_ctx = n_ctx; k->n_ubatch = n_ubatch; k->n_seq = n_seq; k->batch = llama_batch_init(n_ctx, 0, 1);
    return k.release();
}
// adlar: noktali virgulle ayrilmis dugum adlari ("l_out-12;l_out-20"); bos dizge okumayi kapatir.
void wk_dinle(const char * adlar) {
    g_t.ister.clear(); g_t.son.clear();
    std::string s = adlar ? adlar : "", p;
    for (char c : s + ";") { if (c == ';') { if (!p.empty()) g_t.ister.insert(p); p.clear(); } else p += c; }
    g_t.acik = !g_t.ister.empty();
}
int wk_oku(const char * ad, float * out, int cap) {
    auto i = g_t.son.find(ad); if (i == g_t.son.end()) return -1;
    const int n = int(i->second.size()); if (n > cap) return -2;
    std::copy(i->second.begin(), i->second.end(), out); return n;
}
// Donus: tur (0 F32, 1 F16, digerleri duzenlenemez) ya da -1. ne[0] girdi, ne[1] cikti boyutu.
int wk_tensor(void * h, const char * ad, int64_t * ne) {
    auto * t = bul(*static_cast<K *>(h), ad); if (!t) return -1;
    ne[0] = t->ne[0]; ne[1] = t->ne[1]; return int(t->type);
}
int wk_agirlik(void * h, const char * ad, float * out) {
    auto * t = bul(*static_cast<K *>(h), ad); if (!t) return -1;
    std::vector<uint8_t> b(ggml_nbytes(t)); ggml_backend_tensor_get(t, b.data(), 0, b.size());
    if (t->type == GGML_TYPE_F32) { memcpy(out, b.data(), b.size()); return 0; }
    const auto f = ggml_get_type_traits(t->type)->to_float; if (!f) return -2;
    const size_t sb = ggml_row_size(t->type, t->ne[0]);
    for (int64_t r = 0; r < ggml_nrows(t); ++r) f(b.data() + r * sb, out + r * t->ne[0], t->ne[0]);
    return 0;
}
// Tek satir (nicemli tensorlerde de): cikis matrisinde satir = belirtec numarasi.
int wk_satir(void * h, const char * ad, int64_t satir, float * out) {
    auto * t = bul(*static_cast<K *>(h), ad); if (!t || satir < 0 || satir >= ggml_nrows(t)) return -1;
    const size_t sb = ggml_row_size(t->type, t->ne[0]); std::vector<uint8_t> b(sb);
    ggml_backend_tensor_get(t, b.data(), size_t(satir) * sb, sb);
    if (t->type == GGML_TYPE_F32) { memcpy(out, b.data(), sb); return 0; }
    const auto f = ggml_get_type_traits(t->type)->to_float; if (!f) return -2;
    f(b.data(), out, t->ne[0]); return 0;
}
int wk_ekle(void * h, const char * ad, const float * u, const float * v, float s) {
    auto * t = bul(*static_cast<K *>(h), ad); if (!t) return -1;
    if (t->type != GGML_TYPE_F16 && t->type != GGML_TYPE_F32) return -2;
    std::vector<uint8_t> b(ggml_nbytes(t)); ggml_backend_tensor_get(t, b.data(), 0, b.size());
    if (!g_t.yedek.count(ad)) g_t.yedek[ad] = b;
    const int64_t en = t->ne[0], m = t->ne[1]; std::vector<float> r(en);
    for (int64_t o = 0; o < m; ++o) {
        const float a = s * u[o]; if (a == 0) continue;
        if (t->type == GGML_TYPE_F16) {
            auto * p = reinterpret_cast<ggml_fp16_t *>(b.data()) + o * en;
            ggml_fp16_to_fp32_row(p, r.data(), en); for (int64_t i = 0; i < en; ++i) r[i] += a * v[i]; ggml_fp32_to_fp16_row(r.data(), p, en);
        } else { auto * p = reinterpret_cast<float *>(b.data()) + o * en; for (int64_t i = 0; i < en; ++i) p[i] += a * v[i]; }
    }
    ggml_backend_tensor_set(t, b.data(), 0, b.size());
    return 0;
}
int wk_geri(void * h) {
    int n = 0;
    for (auto & p : g_t.yedek) { auto * t = bul(*static_cast<K *>(h), p.first.c_str()); if (!t) return -1; ggml_backend_tensor_set(t, p.second.data(), 0, p.second.size()); ++n; }
    g_t.yedek.clear(); return n;
}
}
