# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

CS 470 classmates and the instructor are the primary audience. During the course demo, they need to see what retrieval adds to a language model's answer and follow the evidence behind the change.

## Product Purpose

Ragged Rocks Trailside Help demonstrates retrieval-augmented generation (RAG) through a support chat for a fictional company. A successful demo lets the audience compare answers to the same question, identify the passage that supports an answer, and inspect the messages sent to the model.

## Positioning

Before RAG and With RAG use the same local model, generation settings, and question. With RAG adds numbered passages and citation instructions. The context inspector exposes the BM25 and Chroma ranks, their reciprocal rank fusion (RRF) scores, and the model input so the audience can trace the comparison.

## Operating Context

The demo runs locally in a browser. The presenter can use a preset or enter a question. Each question produces both answers, and the transcript retains earlier comparisons. **Inspect input** reopens the sources and messages associated with a completed reply.

## Capabilities and Constraints

- Ollama generates responses locally. The documented default is Qwen2.5 7B. An excerpt-based preview is available.
- BM25 and Chroma rank passages from the same Markdown knowledge base. RRF combines the ranks and sends up to three passages to the model.
- Each reply uses the current question independently. The transcript is available for comparison in the browser.
- Generated answers and citations can be incorrect. The inspector shows which evidence was available to the model.

## Evidence on Hand

- [Knowledge base](backend/knowledge/) contains fictional product and support documentation. The TrailTag T4 warranty is 18 months, and the device can store 14 days of samples offline.
- [Demo walkthrough](README.md#demonstrate-the-algorithm) shows how to compare modes with the warranty question and how the offline-recording question illustrates rank fusion.

## Product Principles

- Hold the question and model settings constant across the two modes.
- Keep the path from retrieval ranks to selected passages and model input visible.
- Use examples with answers the audience can verify in the knowledge base.
