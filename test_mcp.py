import asyncio
import sys
from oa_mcp.server import auto_login, query_daily_reports

async def test():
    if len(sys.argv) < 3:
        print("用法: python test_mcp.py <用户名> <密码>")
        return

    username = sys.argv[1]
    password = sys.argv[2]

    result = await auto_login(username, password)
    print(f"登录结果: {result}")

    if "成功" in result:
        reports = await query_daily_reports()
        print(f"日报列表: {reports}")

if __name__ == "__main__":
    asyncio.run(test())
