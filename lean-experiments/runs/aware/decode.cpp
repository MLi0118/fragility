// Continuous CPU batch decoder. stdin contains token IDs, never generated code.
#include "llama.h"
#include <algorithm>
#include <chrono>
#include <iostream>
#include <stdexcept>
#include <vector>

struct Request {
    uint32_t seed;
    int cap;
    std::vector<int> prompt, output;
    llama_sampler *sampler = nullptr;
};

int main(int argc, char **argv) {
    if (argc != 4) return 1;
    int slots = std::stoi(argv[2]), threads = std::stoi(argv[3]);
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = 0;
    auto model = llama_model_load_from_file(argv[1], mp);
    if (!model) return 2;
    auto cp = llama_context_default_params();
    cp.n_seq_max = slots;
    cp.n_ctx = 1024 * slots;
    cp.kv_unified = false;
    cp.n_batch = 3328;
    cp.n_ubatch = 512;
    cp.n_threads = cp.n_threads_batch = threads;
    cp.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_ENABLED;
    auto ctx = llama_init_from_model(model, cp);
    if (!ctx) return 3;
    auto mem = llama_get_memory(ctx);
    auto b = llama_batch_init(cp.n_batch, 0, 1);
    auto add = [&](int token, int pos, int slot, bool logits) {
        int i = b.n_tokens++;
        b.token[i] = token;
        b.pos[i] = pos;
        b.n_seq_id[i] = 1;
        b.seq_id[i][0] = slot;
        b.logits[i] = logits;
    };
    int count;
    while (std::cin >> count) {
        std::vector<Request> requests(count);
        for (auto &r : requests) {
            int size;
            if (!(std::cin >> r.seed >> r.cap >> size) || size <= 0 || r.cap <= 0 ||
                    size + r.cap > int(llama_n_ctx_seq(ctx))) return 4;
            r.prompt.resize(size);
            for (auto &t : r.prompt) if (!(std::cin >> t)) return 5;
        }
        std::vector<int> active(slots, -1);
        int next = 0, done = 0, rounds = 0;
        auto sample = [&](int slot, int index) {
            int id = active[slot];
            auto &r = requests[id];
            int token = llama_sampler_sample(r.sampler, ctx, index);
            r.output.push_back(token);
            if (token == 151645 || token == 151643 || int(r.output.size()) == r.cap) {
                std::cout << id;
                for (int t : r.output) std::cout << ' ' << t;
                std::cout << std::endl;
                llama_sampler_free(r.sampler);
                active[slot] = -1;
                ++done;
            }
        };
        while (done < count) {
            while (next < count) {
                int group = 1;
                while (group < slots && next+group < count &&
                       requests[next+group].prompt == requests[next].prompt) ++group;
                if (std::count(active.begin(),active.end(),-1) < group) break;
                std::vector<int> empty;
                for (int s=0; s<slots && int(empty.size())<group; ++s) {
                    if (active[s] != -1) continue;
                    empty.push_back(s);
                    active[s] = next++;
                    if (!llama_memory_seq_rm(mem,s,-1,-1)) return 6;
                    auto &r = requests[active[s]];
                    auto chain = llama_sampler_chain_init(llama_sampler_chain_default_params());
                    llama_sampler_chain_add(chain, llama_sampler_init_temp(.7f));
                    llama_sampler_chain_add(chain, llama_sampler_init_top_k(20));
                    llama_sampler_chain_add(chain, llama_sampler_init_top_p(.95f,1));
                    llama_sampler_chain_add(chain, llama_sampler_init_dist(r.seed));
                    r.sampler = chain;
                }
                const auto &p = requests[active[empty.front()]].prompt;
                if (next%8==0) std::cerr << "prefill " << next << std::endl;
                b.n_tokens = 0;
                for (size_t j=0; j<p.size(); ++j) add(p[j], j, empty.front(), j+1==p.size());
                if (llama_decode(ctx,b)) return 7;
                for (int s : empty) {
                    if (s!=empty.front()) llama_memory_seq_cp(mem,empty.front(),s,-1,-1);
                    sample(s,-1);
                }
            }
            b.n_tokens = 0;
            for (int s=0; s<slots; ++s) if (active[s]>=0) {
                auto &r = requests[active[s]];
                add(r.output.back(), r.prompt.size()+r.output.size()-1, s, true);
            }
            if (!b.n_tokens) continue;
            if (llama_decode(ctx,b)) return 8;
            for (int j=0; j<b.n_tokens; ++j) sample(b.seq_id[j][0],j);
            if (++rounds%32==0) std::cerr << "round " << rounds << " completed " << done << "/" << count << std::endl;
        }
    }
    llama_batch_free(b);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
}
