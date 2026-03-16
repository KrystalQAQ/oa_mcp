# 发布指南

## 本地使用

直接用 uv 运行：
```bash
uv run oa-mcp
```

## 发布到 PyPI

1. 安装构建工具：
```bash
uv pip install build twine
```

2. 构建包：
```bash
python -m build
```

3. 上传到 PyPI：
```bash
twine upload dist/*
```

## 发布到 GitHub

1. 推送到 GitHub
2. 用户通过 uvx 直接运行：
```bash
uvx --from git+https://github.com/你的用户名/oa-mcp oa-mcp
```

## MCP 配置

发布后，用户在 `~/.claude/settings/mcp.json` 配置：

```json
{
  "mcpServers": {
    "oa": {
      "command": "uvx",
      "args": ["oa-mcp"]
    }
  }
}
```

或从 GitHub：
```json
{
  "mcpServers": {
    "oa": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/你的用户名/oa-mcp", "oa-mcp"]
    }
  }
}
```
