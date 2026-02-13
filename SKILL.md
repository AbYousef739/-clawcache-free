---
name: clawcache-free
description: Free LLM cost tracking + exact-match caching
version: 0.1.0
author: ClawCache Labs
---

# clawcache-free

ClawCache Free - LLM cost tracking and caching.

### Performance Showcase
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
...
📊 Results:
Total Duration: 1.94s (Savings: ~1.5s vs 3.4s)
Cache Hits:     3 / 6 (50% Cache Rate)
✅ Verified: System is tracking costs and caching exact matches.
```

**Pro Version Coming Soon**  
A Pro version is coming soon that will include unlimited usage, advanced reasoning modes, cloud synchronization, and exclusive tools.

### How to use
```bash
clawcache --report
```
Use the `--report` flag to show today's spending report.

### Example prompts
`clawcache --report`

---
**🌐 [www.clawcache.com](https://www.clawcache.com)**  
**📧 [support@clawcache.com](mailto:support@clawcache.com)**

