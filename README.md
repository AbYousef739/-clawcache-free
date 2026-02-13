# clawcache-free

Free LLM cost tracking + exact-match caching

ClawCache Free - LLM cost tracking and caching.

### Features
- Cost tracking with automatic logging
- Exact-match caching using SHA-256 hashing
- SQLite backend
- Rough token estimation (~1.3 tokens per word)
- Support for multiple models (Claude 3.5, GPT-4o, Mistral, Llama 3.3)
- Daily cost report CLI
- Zero dependencies

### Performance Showcase
Running internal simulation tests...

```text
Query 1: What is the capital of France?
   ⏱️  0.5123s | 🔴 API Call ($0.0002)
--------------------------------------------------
Query 2: Explain quantum computing in simple terms
   ⏱️  0.7410s | 🔴 API Call ($0.0002)
--------------------------------------------------
Query 3: What is the capital of France?
   ⏱️  0.0001s | 🟢 Cache Hit ($0.0000)
--------------------------------------------------
Query 4: Write a Python script to sort a list
   ⏱️  0.6892s | 🔴 API Call ($0.0003)
--------------------------------------------------
Query 5: Explain quantum computing in simple terms
   ⏱️  0.0001s | 🟢 Cache Hit ($0.0000)
--------------------------------------------------
Query 6: What is the capital of France?
   ⏱️  0.0001s | 🟢 Cache Hit ($0.0000)
--------------------------------------------------

📊 Showcase Results:
Total Duration: 1.9429s (Savings: ~1.5s vs 3.4s without cache)
Cache Hits:     3 / 6 (50% Cache Rate)
Cost Savings:   ~50% 
✅ Verification Passed: System is tracking costs and caching exact matches.
```

### Usage
```bash
pip install .
clawcache --report
clawcache --version
```

**Pro Version Coming Soon**  
The current version is fully functional. A Pro version is planned with upgrades including unlimited executions, higher rate limits, premium model access, cloud sync, priority support, and advanced capabilities.

Star the repo to stay updated on the Pro launch.

---
**🌐 [www.clawcache.com](https://www.clawcache.com)**  
**📧 [support@clawcache.com](mailto:support@clawcache.com)**

