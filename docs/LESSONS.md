# Lessons learned: local-llm-rag-lab

## What went wrong, and the fix

1. **Chroma's default telemetry sends data out.** It was not obvious until a test warning and a check of the library's telemetry module. Fix: disable it in code, before import. Lesson: read the defaults of every library you use, especially the ones that touch the network.

2. **A tool that depends on a personal workspace cannot be published as is.** The first instinct was to publish the working folder. Fix: rewrite the idea as a small standalone tool. Lesson: publish the design, not the mess. Decide what is public before you start, not after.

3. **Tests that need a model server are fragile.** Fix: an offline, deterministic embedder for tests, and a separate, recorded end-to-end run against the real model. Lesson: keep the unit tests fast and dependency-free, and record the real run as evidence.

## Things that worked

- **Hashing content, not timestamps,** for incremental ingestion. A second run on unchanged files embedded nothing (verified on real data).
- **Pure chunking functions** with their own tests made the boundary logic easy to check.
- **Checking the environment first** found a matching virtual environment, so nothing new had to be installed.

## Still open
- Chroma prints a deprecation warning from its own telemetry module during tests. It comes from the library, not this code. Revisit when Chroma releases a fix.
- The answer step (a local chat model that writes an answer from retrieved chunks) is not built.
- Retrieval has only been checked on two documents. A real evaluation needs a larger, labelled set.
