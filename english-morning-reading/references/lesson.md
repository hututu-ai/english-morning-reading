# 排课与声音

课时文件的 title 为课名，focus 为本课目标，items 按教学顺序。每项提供 id、en、zh；kind 可选 word（默认）、transfer（先试读）、sentence。quiz 指定是否加入本轮检测。枚举词条、句子和题号时始终引用同一记录。

groups 按发音顺序记录字母位置与音素。at 使用从 0 开始的字符索引数组，支持 make 的 [1,3] 同时标示 a 和 e。sound 使用 IPA。clip 引用同目录的本地真人录音，credit 记录录音来源和授权；由教师自录时注明自录者与允许的用途。重音另用 stress 表示同一词中需加粗下划线的字母位置。在没有真人音素的页面允许教师点选组块带读。train 第一次先隐藏中文和所有提示，独立试读后才显示。said 的 ai 为 /e/（英音常见宽式记法）；不能照搬 rain 的 /eɪ/。benefit 等多音节词可用 syllables（按原拼写拆分的字符串数组）和 stress 呈现。不要把单词分音节与字母—音素对应混淆。

audio 引用整词或整句音频。phrases 是意群和中文释义的二元数组；按原句准确分段。cues 可选，为已核实的词起始秒数数组，与空格分词一一对应。缺少时间标记时按整句展示。numbers 可选，使用字符串题号映射到英文报号音频文件。所有音频路径相对于 JSON。优先使用 MP3 或 WAV。单词、复合词和多读音词须与这节课的词义和词性匹配。

Kokoro 默认英式女声 bf_emma，备课时一次性生成并缓存，使用同口音的独立音素录音。若需美音，用 --voice af_heart 并换用相应真人音库。句内保留语流，跟读留白放在句末。短词合成质量需要抽查，尤其是词尾和重音。授权的教材音频可直接覆盖合成。参考 https://huggingface.co/hexgrad/Kokoro-82M 和 https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md 。

格式见 assets/example.json。一个词的 at 索引不可重叠；发音未说明的字母保留原样。检测顺序固定，点击新一轮后才重排。浅青柠 #c7e97a 只高亮当前内容，鲜绿 #84cc16 用于小进度标记。中文使用思源黑体或平台黑体，英文使用 Space Grotesk 或系统后备字体。
小批量配音可通过 Kokoro 官方演示页 https://huggingface.co/spaces/hexgrad/Kokoro-TTS 完成。公开示例词句逐段选择 Emma 与 CPU，点 Generate 并下载 WAV。将音频路径写入 audio 和 numbers，再运行构建器。真人音素仍以单独的 clip 提供。assets/example-audio 内含官方演示生成的七段 Emma 范读及报号，示例课可直接断网构建。
