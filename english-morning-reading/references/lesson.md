# 排课与声音

课时文件的 title 为课名，focus 为本课目标，items 按教学顺序。每项提供 id、en、zh；kind 可选 word（默认）、transfer（先试读）、sentence。quiz 指定是否加入本轮检测。枚举词条、句子和题号时始终引用同一记录。

groups 按发音顺序记录字母位置与音素。at 使用从 0 开始的字符索引数组，支持 make 的 [1,3] 同时标示 a 和 e。sound 使用 IPA。clip 引用同目录的本地真人录音，credit 记录录音来源和授权；由教师自录时注明自录者与允许的用途。重音另用 stress 表示同一词中需加粗下划线的字母位置。在没有真人音素的页面允许教师点选组块带读。train 第一次先隐藏中文和所有提示，独立试读后才显示。said 的 ai 为 /e/（英音常见宽式记法）；不能照搬 rain 的 /eɪ/。benefit 等多音节词可用 syllables（按原拼写拆分的字符串数组）和 stress 呈现。不要把单词分音节与字母—音素对应混淆。

audio 引用整词或整句音频。phrases 是意群和中文释义的二元数组；按原句准确分段。cues 可选，为已核实的词起始秒数数组，与空格分词一一对应。缺少时间标记时按整句展示。numbers 可选，使用字符串题号映射到英文报号音频文件。所有音频路径相对于 JSON。优先使用 MP3 或 WAV。单词、复合词和多读音词须与这节课的词义和词性匹配。

Kokoro 默认英式女声 bf_emma，备课时一次性生成并缓存，优先使用同口音的独立音素录音。内置示例使用美式真人分音并注明口音。若需美音，用 --voice af_heart 并换用相应真人音库。句内保留语流，跟读留白放在句末。短词合成质量需要抽查，尤其是词尾和重音。授权的教材音频可直接覆盖合成。参考 https://huggingface.co/hexgrad/Kokoro-82M 和 https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md 。

格式见 assets/example.json。一个词的 at 索引不可重叠；发音未说明的字母保留原样。检测顺序固定，点击新一轮后才重排。浅青柠 #c7e97a 只高亮当前内容，鲜绿 #84cc16 用于小进度标记。中文使用思源黑体或平台黑体，英文使用 Space Grotesk 或系统后备字体。
小批量配音可通过 Kokoro 官方演示页 https://huggingface.co/spaces/hexgrad/Kokoro-TTS 完成。公开示例词句逐段选择 Emma 与 CPU，点 Generate 并下载 WAV。将音频路径写入 audio 和 numbers，再运行构建器。真人音素仍以单独的 clip 提供。assets/example-audio 内含两份课件使用的 Emma 范读及第 1 至 25 题的报号，示例课可直接断网构建。

## 词句与复习设置

kind 也支持 phrase。pos 填本课词性。例句的 target 引用词条 id，用于同步展示目标词与本课义。emphasis 是从 0 开始的词下标，标记句中重点。phrases 用于逐意群显示译文。syllableCues 逐音节填写录音中的起始秒数。cues 与 syllableCues 都跟随播放进度与倍速。已对齐的音轨应保留 cueAudioHash，换音频时重新对齐。

已有录音和已对齐的示例可在断网时直接构建。处理新的词句录音时，安装 ffmpeg、numpy 和 onnxruntime，取得 [对齐模型及词表](https://huggingface.co/Xenova/wav2vec2-base-960h/tree/main) 的 onnx/model_quantized.onnx 和 vocab.json。执行下列命令，随后抽查难词与连读处的边界。

```sh
python3 scripts/build_lesson.py assets/review-25.json lesson.html
python3 scripts/build_lesson.py lesson.json lesson.html --align-model model_quantized.onnx --align-vocab vocab.json
```

groups 中显式提供的 clip 和 credit 优先。构建器可自动匹配 assets/phonemes/catalog.json 内的七个真人分音，其他音素需提供对应录音。示例中 rain 与 said 用来对比同一个 ai 的不同发音。整词、句子与报号用英式 Emma；分音为美式真人示范，出处位于成品的教师设置。

prompt 取 english 或 both，控制听写时是否同时写出中文意思。quiz 为 false 的教学卡不进入检测。答案默认折起。支持逐题收放、整页或全班核对、全览、单题放大和相邻题切换。默写按字号和窗口实际可用空间分页。

课时可设置 dictation，例如 `"dictation": {"repeats": 2, "writingSeconds": 15}`。遍数可选 1、2、3，书写时间可选 5、10、15、20、30 秒。老师当堂仍可在「教师设置」调整。
