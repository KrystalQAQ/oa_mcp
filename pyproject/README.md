# OA MCP Server

MCP 服务器，用于 OA 系统操作（日报、请假）。

## 安装

```bash
uv pip install -e .
```

## 配置

在 `~/.claude/settings/mcp.json` 中添加：

```json
{
  "mcpServers": {
    "oa": {
      "command": "uv",
      "args": ["run", "oa-mcp"]
    }
  }
}
```

## 工具

- `get_captcha()` - 获取验证码（Base64）
- `login(username, password, captcha)` - 登录
- `query_daily_reports(page, size)` - 查询日报
- `query_leaves(page, size)` - 查询请假
- `submit_daily_report(content, date)` - 提交日报
- `submit_leave(leave_type, start, end, hours, reason, affect)` - 提交请假

## 使用示例

```
获取验证码
登录 OA，用户名 xxx，密码 xxx，验证码 1234
查询我的日报
提交今天的日报：完成了功能开发
提交请假申请，病假，从 2026-03-13 09:00 到 2026-03-13 18:00，8小时，原因：身体不适
```
