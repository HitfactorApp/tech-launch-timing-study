# Onset gate

This file checks the onset date (the day a topic first spread on YouTube) against the public launch
date. It was filled in before the pre-registration tag, from the `--onset-sample` order, with the
source rule in the pre-registration. An AI assistant working for the study author did the searches
and wrote each row. The result line is computed by `freeze.py --check-gate`, which refuses a
line that does not match the table.

| draw | topic id | onset | launch date or no launch | kind | source URL |
|---|---|---|---|---|---|
| 1 | gpt 5.5 | 2026-04-19 | 2026-04-23 | release | https://openai.com/index/introducing-gpt-5-5/ |
| 2 | cve-2023-23397 | 2023-03-17 | 2023-03-14 | security | https://www.microsoft.com/en-us/msrc/blog/2023/03/microsoft-mitigates-outlook-elevation-of-privilege-vulnerability |
| 3 | happyhorse | 2026-04-28 | 2026-04-28 | release | https://www.alibabacloud.com/blog/alibaba-rolls-out-happyhorse-1-0-in-limited-beta_603068 |
| 4 | kling 2.0 | 2025-04-15 | 2025-04-15 | release | https://ir.kuaishou.com/news-releases/news-release-details/kling-ai-advances-20-era-empowering-everyone-tell-great-stories/ |
| 5 | wordpress 6.5 | 2024-02-13 | 2024-02-13 | release | https://wordpress.org/news/2024/02/wordpress-6-5-beta-1/ |
| 6 | wan 2.6 | 2025-12-17 | 2025-12-16 | release | https://www.alibabacloud.com/en/press-room/alibaba-unveils-wan2-6-series-enabling-everyone |
| 7 | seedance 2.0 | 2026-02-08 | 2026-02-12 | release | https://seed.bytedance.com/en/blog/official-launch-of-seedance-2-0/ |
| 8 | qwen3 | 2025-04-28 | 2025-04-29 | release | https://qwenlm.github.io/blog/qwen3/ |
| 9 | m2.7 | 2026-03-17 | 2026-03-18 | release | https://www.minimax.io/blog |
| 10 | qwen 3.5 | 2026-02-16 | 2026-02-16 | release | https://github.com/AlibabaCloud-Official/Qwen3.6 |
| 11 | mac mini m4 | 2024-11-12 | 2024-10-29 | release | https://www.apple.com/newsroom/2024/10/apples-new-mac-mini-is-more-mighty-more-mini-and-built-for-apple-intelligence/ |
| 12 | topologi | 2025-12-23 | no launch | other | - |
| 13 | nextjs 13 | 2022-10-27 | 2022-10-25 | release | https://nextjs.org/blog/next-13 |
| 14 | google veo3 | 2025-05-21 | 2025-05-20 | release | https://blog.google/innovation-and-ai/products/generative-media-models-io-2025/ |
| 15 | claude 4.5 | 2025-09-30 | 2025-09-29 | release | https://www.anthropic.com/news/claude-sonnet-4-5 |
| 16 | m2.5 | 2026-02-11 | 2026-02-12 | release | https://www.minimax.io/news/minimax-m25 |
| 17 | midjourney v5 | 2023-03-09 | 2023-03-15 | release | https://docs.midjourney.com/hc/en-us/articles/33329788681101-Legacy-Features |
| 18 | vidu ai | 2024-08-03 | 2024-04-27 | release | https://jxj.beijing.gov.cn/hyjj/xzscl/202405/t20240514_3680203.html |
| 19 | minimax m2 | 2025-10-27 | 2025-10-27 | release | https://www.minimax.io/news/minimax-m2 |
| 20 | deepseek-v3 | 2024-12-25 | 2024-12-26 | release | https://www.deepseek.com/en/news/deepseek-v3/ |
| 21 | chatgpt 5.2 | 2025-12-10 | 2025-12-11 | release | https://openai.com/index/introducing-gpt-5-2/ |
| 22 | glm 5.1 | 2026-03-27 | 2026-04-08 | release | https://z.ai/blog/glm-5.1 |
| 23 | bolt.diy | 2024-12-12 | 2024-12-11 | release | https://www.youtube.com/watch?v=p8BTuuTr5iU |
| 24 | hidream | 2025-04-11 | 2025-04-07 | release | https://github.com/HiDream-ai/HiDream-I1/blob/main/README.md |
| 25 | gpt-5.2 | 2025-12-04 | 2025-12-11 | release | https://openai.com/index/introducing-gpt-5-2/ |
| 26 | claude skills 2.0 | 2026-03-04 | 2026-03-03 | release | https://claude.com/resources/articles/improving-skill-creator-test-measure-and-refine-agent-skills |
| 27 | ltx-2.3 | 2026-03-06 | 2026-03-05 | release | https://novoads.ai/en/blog/what-is-ltx-2-3 |
| 28 | grok-1 | 2024-03-17 | 2024-03-17 | release | https://x.ai/news/grok-os |
| 29 | cve-2025-55182 | 2025-12-04 | 2025-12-03 | security | https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components |
| 30 | memgpt | 2023-10-17 | 2023-10-12 | release | https://arxiv.org/abs/2310.08560 |
| 31 | veo 2 | 2024-12-17 | 2024-12-16 | release | https://blog.google/innovation-and-ai/models-and-research/google-labs/video-image-generation-update-december-2024/ |
| 32 | wan 2.1 | 2025-02-26 | 2025-02-25 | release | https://www.alibabacloud.com/en/press-room/alibaba-introduces-open-source-model-for-video |
| 33 | yolov8 | 2023-01-10 | 2023-01-10 | release | https://docs.ultralytics.com/models/yolov8 |
| 34 | vibevoice | 2025-08-25 | 2025-08-25 | release | https://github.com/microsoft/VibeVoice |
| 35 | dall 3 | 2023-09-20 | 2023-09-20 | release | https://openai.com/index/dall-e-3/ |
| 36 | yolo26 | 2026-01-16 | 2025-09-25 | release | https://www.ultralytics.com/blog/meet-ultralytics-yolo26-a-better-faster-smaller-yolo-model |
| 37 | grok 2 | 2024-08-13 | 2024-08-13 | release | https://x.ai/news/grok-2 |
| 38 | 270m | 2025-08-14 | 2025-08-14 | release | https://developers.googleblog.com/en/introducing-gemma-3-270m/ |
| 39 | ios 26 | 2025-06-04 | 2025-06-09 | release | https://www.apple.com/newsroom/2025/06/apple-elevates-the-iphone-experience-with-ios-26/ |
| 40 | seedream 4.5 | 2025-12-03 | 2025-12-03 | release | https://www.byteplus.com/en/blog/seedream4-5 |
| 41 | google turboquant | 2026-03-25 | 2026-03-24 | release | https://research.google/blog/turboquant-redefining-ai-efficiency-with-extreme-compression/ |
| 42 | llama 3.3 | 2024-12-06 | 2024-12-06 | release | https://ai.meta.com/blog/future-of-ai-built-with-llama/ |
| 43 | chainlit | 2023-06-03 | 2023-03-31 | release | https://pypi.org/project/chainlit/#history |
| 44 | midjourney 5.2 | 2023-06-23 | 2023-06-22 | release | https://docs.midjourney.com/hc/en-us/articles/33329788681101-Legacy-Features |
| 45 | chatgpt o3 | 2025-01-31 | 2024-12-20 | release | https://techcrunch.com/2024/12/20/openai-announces-new-o3-model/ |
| 46 | r1 locally | 2025-01-22 | 2025-01-20 | release | https://deepseek.com/en/news/deepseek-r1/ |
| 47 | genie 3 | 2025-08-05 | 2025-08-05 | release | https://deepmind.google/blog/genie-3-a-new-frontier-for-world-models/ |
| 48 | gpt o1 | 2024-09-12 | 2024-09-12 | release | https://openai.com/index/introducing-openai-o1-preview/ |
| 49 | langgraph | 2024-01-25 | 2024-01-17 | release | https://www.langchain.com/blog/langgraph |
| 50 | discovery scan-ta | 2025-12-07 | 2025-12-07 | other | https://nginx0.github.io/posts/tryhackme-aoc2025-day7/ |
| 51 | chatgpt 4o | 2024-05-13 | 2024-05-13 | release | https://openai.com/index/hello-gpt-4o/ |
| 52 | silksong | 2025-09-03 | 2019-02-14 | release | https://www.teamcherry.com.au/blog/hollow-knight-silksong-revealed/ |
| 53 | nlweb | 2025-05-23 | 2025-05-19 | release | https://news.microsoft.com/source/features/company-news/introducing-nlweb-bringing-conversational-interfaces-directly-to-the-web |
| 54 | z-image-turbo | 2025-11-29 | 2025-11-26 | release | https://trymorse.ai/blog/z-image-turbo |
| 55 | z-image | 2025-11-27 | 2025-11-26 | release | https://trymorse.ai/blog/z-image-turbo |
| 56 | grok 4.1 | 2025-11-17 | 2025-11-17 | release | https://data.x.ai/2025-11-17-grok-4-1-model-card.pdf |
| 57 | o1 model | 2024-09-12 | 2024-09-12 | release | https://openai.com/index/introducing-openai-o1-preview/ |
| 58 | o1-preview | 2024-09-12 | 2024-09-12 | release | https://openai.com/index/introducing-openai-o1-preview/ |
| 59 | ios 16 | 2022-06-06 | 2022-06-06 | release | https://www.apple.com/newsroom/2022/06/apple-unveils-new-ways-to-share-and-communicate-in-ios-16/ |
| 60 | angular 18 | 2024-05-20 | 2024-05-22 | release | https://blog.angular.dev/angular-v18-is-now-available-e79d5ac0affe |
| 61 | google veo 3 | 2025-05-20 | 2025-05-20 | release | https://blog.google/innovation-and-ai/products/generative-media-models-io-2025/ |

result: fail
