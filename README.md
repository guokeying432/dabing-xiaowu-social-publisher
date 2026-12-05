# 大冰小屋 · 双平台发布 Skill

从本地成片抽取封面，为抖音和小红书分别准备标题、简介和话题。支持原片毛笔字封面和橙黄剪纸封面。可以只做封面预览，也可以在明确授权后上传并填写发布页，留给本人作最后检查。

**标签**　大冰小屋

## 在 Codex 中使用

将仓库克隆到本机技能目录，然后打开一个新的 Codex 会话。

```sh
git clone https://github.com/guokeying432/dabing-xiaowu-social-publisher.git "${CODEX_HOME:-$HOME/.codex}/skills/classroom-social-publisher"
```

附上视频后可以说「用双平台发布 Skill 做封面，到封面这一步停下来」。确认封面与文案后，再指定上传平台。

## 本地试用

需要 Python 3.9 或以上、Pillow 10 或以上、FFmpeg 和 FFprobe。用下列命令抽取练习视频的候选帧。

```sh
python3 scripts/publisher.py inspect --video examples/封面练习.mp4 --out ./预览
```

[技能入口](SKILL.md) · [学生使用卡](references/start.md) · [双平台填表](references/auto-fill.md) · [字体许可](assets/OFL-Ma-Shan-Zheng.txt)
