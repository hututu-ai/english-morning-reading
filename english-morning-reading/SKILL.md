---
name: english-morning-reading
description: Turn English textbook pages, word lists, sentences or review sheets into a classroom-ready single HTML for 英语早读、一体机、自然拼读、跟读、听写、默写和对答案. Use for building or revising a projected English morning reading lesson with free natural narration and reusable teacher recordings.
---

# 图图英语早读台

拿到材料就制作课件。使用本目录自带的播放器与构建器。assets/example.json 是四张卡的拼读入门课，assets/review-25.json 是可离线构建的 28 张教学卡、25 题复习课。只在缺少任何可用英语材料时向老师索取。

1. 读取原材料及已有课件。按指定年级、时长、口音挑选重点。保留原文、词性和语境义。列出辨认不清的条目。未指定口音时使用英音。AI 补充的迁移词默认排除在听写外。
2. 阅读 references/lesson.md。按 assets/example.json 编写本次课程 JSON。用一个已知规律串起示范、合读、撤提示试读和句中运用。标出例外。高年级重点放在难词、重音与长句意群。把教师指定的听写遍数和书写秒数写进 dictation，并验证打开课件时的默认值。按录音时长、每题遍数、书写与跟读停顿估算时间，超时先缩减次要词。
3. 区分独立音素、整词和整句。音素用自录或已获再分发许可的真人示范；构建器可按 sound 匹配自带的七个美式真人音素，也可用教师指定的录音覆盖。标注分音与整词各自的口音。只有整词录音时，写明该词由老师示范拆音。整句以完整音轨生成，按确切时间点绑定高亮。需要对齐新语音时使用 --align-model 和 --align-vocab，见 references/lesson.md。禁止使用字母名、念音标符号或机械定时切字伪装音素示范。
4. 优先复用老师提供的录音。在有 Kokoro 英语依赖和模型的备课机运行以下命令。英音课缺少词句录音且备课机没有模型时，可运行 `python3 scripts/prepare_voice.py 配音台.html --lesson lesson.json`。打开生成的备课页，点「配音并制作课件」，下载最终有声 HTML。备课页可保留已设计的拼读分组、提示、题序与已有音频。无需老师开通云服务。只有声课件下载并验证后，才可报告完成；可用老师已有的、授权的其他自然录音替代。免费本地合成无需 API key。渲染器只用 Python 标准库；只在需要合成时使用 kokoro、soundfile 及其英语运行依赖。
   
   python3 scripts/build_lesson.py lesson.json lesson.html --kokoro
   
   已提供全套音频时去掉 --kokoro。生成器还会为每一题准备英文报号。保存好本轮文件以便复用。只有在音频确实缺失且无法补齐时，用 --preview 输出明确标识的教学预览，向老师说清缺少什么。不得把预览称作离线有声成品。
5. 验收最终 HTML。断网打开，确认拼读高亮、试读留白、听写报号和遍数、暂停、下一题、中文默写计时、同题号的答案收放、全览和单题放大。横屏验收 25 题全览，并在增大字号后检查大字分页。字母组合不应拆亮。检测页不能显示目标词。用本机实际可用浏览器检查横屏、触屏控件及字号。仅在试听过相应录音后报告音质。
6. 交付单个 HTML，并附一段备课摘要，列目标、年级、时长、补充材料、真人音素和整词范读覆盖情况。区分实际验证的设备与待验证的设备。
