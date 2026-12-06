# 桌宠 Desktop Pet

一个常驻 Windows 桌面的透明小窗口：双击它说话，回答显示在头顶的气泡里，右键退出。背后的模型可以是任何 OpenAI 兼容接口（DeepSeek、火山方舟、通义、OpenAI、本地 Ollama 都行）。

exe 由 GitHub Actions 自动构建，本地不需要装 Python。

## 怎么用

**第一步：下载 exe**

打开本仓库的 `Actions` 页面 → 点最新一次 `build-windows-exe` → 页面底部 `Artifacts` 里下载 `DesktopPet-windows.zip` → 解压得到 `DesktopPet.exe`。

**第二步：准备配置**

在 exe 旁边新建一个 `config.json`，内容照抄 `config.example.json`，把 Key 换成你自己的：

```json
{
  "base_url": "https://api.deepseek.com/v1",
  "model": "deepseek-chat",
  "api_key": "sk-你自己的key"
}
```

**第三步：双击运行**

- 出现一个小家伙，浮在最上层
- 按住左键可以拖动位置
- **双击**它，输入问题，回答会显示在上方气泡里
- **右键**可以退出

## 换成自己的形象

把你喜欢的角色图命名为 `pet.png`，放在 exe 同目录，程序会自动用它替换默认的蓝色小球。

建议用透明背景的方形 PNG，边长 512 左右。

## 关于密钥

`config.json` 已经在 `.gitignore` 里，不会被提交。仓库里只有 `config.example.json` 这个占位模板。

提交前可以验证一次：

```bash
git check-ignore -v config.json
```

有输出说明它被正确忽略了。

## 本地运行（可选）

```bash
pip install -r requirements.txt
python pet.py
```

## 结构

```
pet.py                    主程序
config.example.json       配置模板
requirements.txt          依赖
.github/workflows/build.yml   自动构建 Windows exe
```

## 说明

默认角色是用代码画出来的一个圆形小动物，不依赖任何图片资源，所以仓库里没有二进制文件。想换成图片形象，放一个 `pet.png` 就行。