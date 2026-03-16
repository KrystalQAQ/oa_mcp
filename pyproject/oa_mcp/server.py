from fastmcp import FastMCP
import httpx
import hashlib
import base64
import ddddocr
import json
from typing import Dict, Any

mcp = FastMCP("OA System")
ocr = ddddocr.DdddOcr(show_ad=False)

_session = {
    "cookies": {},
    "base_url": "https://oa.sczlcq.com",
    "uid": None
}

def format_response(success: bool, data: Any = None, message: str = "") -> str:
    """统一返回格式"""
    return json.dumps({"success": success, "data": data, "message": message}, ensure_ascii=False, indent=2)

def handle_http_error(status_code: int, response_text: str = "") -> str:
    """统一错误处理"""
    if status_code == 401:
        return format_response(False, message="认证失败，请重新登录")
    elif status_code == 403:
        return format_response(False, message="权限不足，无法访问该资源")
    elif status_code >= 500:
        return format_response(False, message=f"服务器错误 ({status_code})，请稍后重试")
    else:
        error_msg = response_text[:200] if response_text else "未知错误"
        return format_response(False, message=f"请求失败 ({status_code}): {error_msg}")

@mcp.tool()
async def check_login_status() -> str:
    """检查当前登录状态

    Returns:
        JSON 格式：
        - success: 是否已登录
        - data.uid: 当前登录用户ID
        - data.has_cookies: 是否有有效 cookies
    """
    is_logged_in = bool(_session["uid"] and _session["cookies"])
    return format_response(
        success=is_logged_in,
        data={"uid": _session["uid"], "has_cookies": bool(_session["cookies"])},
        message="已登录" if is_logged_in else "未登录，请先调用 auto_login 或 login"
    )

@mcp.tool()
async def get_captcha() -> str:
    """获取验证码图片（返回 Base64 编码）

    用于手动登录流程，获取验证码后需要人工识别。
    建议直接使用 auto_login 工具自动识别验证码。

    Returns:
        JSON 格式：
        - success: 是否成功
        - data.captcha_base64: Base64 编码的验证码图片
        - message: 提示信息
    """
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/public/checkCode",
                json={"os": 0, "type": "webLogin"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            _session["cookies"] = dict(resp.cookies)
            captcha_b64 = base64.b64encode(resp.content).decode()
            return format_response(True, {"captcha_base64": captcha_b64}, "验证码获取成功，请识别后调用 login")
    except Exception as e:
        return format_response(False, message=f"获取验证码失败: {str(e)}")

@mcp.tool()
async def login(username: str, password: str, captcha: str) -> str:
    """手动登录 OA 系统（需要先调用 get_captcha 获取验证码）

    使用流程：
    1. 调用 get_captcha 获取验证码图片
    2. 人工识别验证码
    3. 调用此函数登录

    建议：直接使用 auto_login 自动完成验证码识别和登录

    Args:
        username: 用户名
        password: 密码（明文，会自动 MD5 加密）
        captcha: 验证码文本（人工识别的结果）

    Returns:
        JSON 格式：
        - success: 是否登录成功
        - data.uid: 登录的用户ID
        - message: 登录结果信息
    """
    if not _session["cookies"]:
        return format_response(False, message="请先调用 get_captcha 获取验证码")

    try:
        pwd_md5 = hashlib.md5(password.encode()).hexdigest()

        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/public/login",
                json={"passport": username, "password": pwd_md5, "checkcode": captcha, "type": "webLogin", "os": 0}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            data = resp.json()
            if data.get("success"):
                _session["cookies"].update(dict(resp.cookies))
                _session["uid"] = username
                return format_response(True, {"uid": username}, "登录成功")
            return format_response(False, message=f"登录失败: {data.get('message', '验证码错误或账号密码错误')}")
    except Exception as e:
        return format_response(False, message=f"登录异常: {str(e)}")

@mcp.tool()
async def auto_login(username: str, password: str) -> str:
    """自动登录 OA 系统（推荐使用，自动识别验证码）

    使用 OCR 自动识别验证码并完成登录，无需人工干预。
    这是最便捷的登录方式。

    Args:
        username: 用户名
        password: 密码（明文，会自动 MD5 加密）

    Returns:
        JSON 格式：
        - success: 是否登录成功
        - data.uid: 登录的用户ID
        - data.captcha: OCR 识别的验证码（用于调试）
        - message: 登录结果信息
    """
    try:
        async with httpx.AsyncClient() as client:
            # 获取验证码
            resp = await client.post(
                f"{_session['base_url']}/api/sei/public/checkCode",
                json={"os": 0, "type": "webLogin"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            _session["cookies"] = dict(resp.cookies)
            captcha_text = ocr.classification(resp.content)

            # 登录
            pwd_md5 = hashlib.md5(password.encode()).hexdigest()
            resp = await client.post(
                f"{_session['base_url']}/api/sei/public/login",
                json={"passport": username, "password": pwd_md5, "checkcode": captcha_text, "type": "webLogin", "os": 0},
                cookies=_session["cookies"]
            )

            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            data = resp.json()
            if data.get("success"):
                _session["cookies"].update(dict(resp.cookies))
                _session["uid"] = username
                return format_response(True, {"uid": username, "captcha": captcha_text}, "登录成功")
            return format_response(False, {"captcha": captcha_text}, f"登录失败: {data.get('message', '验证码识别错误或账号密码错误')}")
    except Exception as e:
        return format_response(False, message=f"自动登录异常: {str(e)}")

@mcp.tool()
async def query_daily_reports(page: int = 1, size: int = 10) -> str:
    """查询当前用户的日报列表

    Args:
        page: 页码，从 1 开始，默认第 1 页
        size: 每页数量，默认 10 条

    Returns:
        JSON 格式：
        - success: 是否成功
        - data: 日报列表数组，每条包含：
            - DR_ID: 日报ID
            - DR_TIME: 日期 (YYYY-MM-DD)
            - DR_HOUR: 工时
            - P_ID: 项目ID
            - DR_SUMMARIZE: 工作总结
            - DR_PROBLEM: 遇到的问题
            - DR_ARRANGE: 明日安排
            - DR_STATUS: 状态 (10=待审核, 20=已审核)
            - DR_AUDIT: 审核人
            - DR_AUDIT_HOUR: 审核工时
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    try:
        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/query",
                json={"head": {"module": "sc_dailyreport"}, "option": {"fields": "DR_AUDIT,DR_AUDIT_HOUR,DR_STATUS,DR_TIME,DR_HOUR,P_ID,DR_SUMMARIZE,DR_PROBLEM,DR_ARRANGE,DR_ID", "order": "_C_TIME DESC", "filter": [{"_C_UID": _session["uid"]}], "page": page, "size": size}},
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, result.get("data"), f"查询成功，共 {len(result.get('data', []))} 条记录")
            return format_response(False, message=result.get("message", "查询失败"))
    except Exception as e:
        return format_response(False, message=f"查询日报异常: {str(e)}")

@mcp.tool()
async def query_projects() -> str:
    """查询项目列表

    获取所有可用项目，用于提交日报时选择项目ID。

    Returns:
        JSON 格式：
        - success: 是否成功
        - data: 项目列表数组，每条包含：
            - P_ID: 项目ID（提交日报时需要）
            - P_NAME: 项目名称
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    try:
        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/query",
                json={"head": {"module": "sc_project"}, "option": {"fields": "pro_id,pro_name"}},
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, result.get("data"), f"查询成功，共 {len(result.get('data', []))} 个项目")
            return format_response(False, message=result.get("message", "查询失败"))
    except Exception as e:
        return format_response(False, message=f"查询项目异常: {str(e)}")

@mcp.tool()
async def query_leaves(page: int = 1, size: int = 10) -> str:
    """查询当前用户的请假列表

    Args:
        page: 页码，从 1 开始，默认第 1 页
        size: 每页数量，默认 10 条

    Returns:
        JSON 格式：
        - success: 是否成功
        - data: 请假列表数组，每条包含：
            - L_ID: 请假ID
            - L_TYPE: 请假类型（事假/病假/年假等）
            - L_START: 开始时间 (YYYY-MM-DD HH:mm)
            - L_END: 结束时间 (YYYY-MM-DD HH:mm)
            - L_HOUR: 请假时长（小时）
            - L_REASON: 请假原因
            - L_AFFECT: 工作影响
            - L_STATUS: 状态 (10=待审核, 20=已审核)
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    try:
        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/query",
                json={"head": {"module": "sc_leave"}, "option": {"fields": "L_STATUS,L_TYPE,L_START,L_END,L_HOUR,L_REASON,L_AFFECT,L_ID", "order": "_C_TIME DESC", "filter": [{"_C_UID": _session["uid"]}], "page": page, "size": size}},
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, result.get("data"), f"查询成功，共 {len(result.get('data', []))} 条记录")
            return format_response(False, message=result.get("message", "查询失败"))
    except Exception as e:
        return format_response(False, message=f"查询请假异常: {str(e)}")

@mcp.tool()
async def submit_daily_report(date: str, hour: float, project_id: str, summarize: str, problem: str = "", arrange: str = "") -> str:
    """提交日报

    Args:
        date: 日期，格式 YYYY-MM-DD（如 2026-03-12）
        hour: 工时，必须大于 0（如 8.0 表示 8 小时）
        project_id: 项目ID，通过 query_projects 获取
        summarize: 今日工作总结，不能为空
        problem: 遇到的问题（可选）
        arrange: 明日工作安排（可选）

    Returns:
        JSON 格式：
        - success: 是否提交成功
        - data.dr_id: 生成的日报ID
        - message: 提交结果信息
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    # 输入验证
    if not date or len(date) != 10:
        return format_response(False, message="日期格式错误，应为 YYYY-MM-DD")
    if hour <= 0:
        return format_response(False, message="工时必须大于 0")
    if not project_id:
        return format_response(False, message="项目ID不能为空，请先调用 query_projects 获取")
    if not summarize:
        return format_response(False, message="工作总结不能为空")

    try:
        import uuid
        dr_id = str(uuid.uuid4()).replace("-", "")[:32]

        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/save",
                json={
                    "head": {"module": "sc_dailyreport"},
                    "data": [{
                        "action": "add",
                        "rows": [{
                            "row": {
                                "DR_ID": dr_id,
                                "DR_STATUS": 10,
                                "DR_TIME": date,
                                "DR_HOUR": hour,
                                "P_ID": project_id,
                                "DR_SUMMARIZE": summarize,
                                "DR_PROBLEM": problem,
                                "DR_ARRANGE": arrange
                            }
                        }]
                    }]
                },
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, {"dr_id": dr_id}, "日报提交成功")
            return format_response(False, message=result.get("message", "提交失败"))
    except Exception as e:
        return format_response(False, message=f"提交日报异常: {str(e)}")

@mcp.tool()
async def edit_daily_report(dr_id: str, hour: float = None, project_id: str = None, summarize: str = None, problem: str = None, arrange: str = None) -> str:
    """编辑已提交的日报

    Args:
        dr_id: 日报ID（通过 query_daily_reports 获取）
        hour: 工时（可选，不传则不修改）
        project_id: 项目ID（可选，不传则不修改）
        summarize: 工作总结（可选，不传则不修改）
        problem: 遇到的问题（可选，不传则不修改）
        arrange: 明日安排（可选，不传则不修改）

    Returns:
        JSON 格式：
        - success: 是否编辑成功
        - message: 编辑结果信息
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    if not dr_id:
        return format_response(False, message="日报ID不能为空")

    # 构建要修改的字段
    row = {}
    if hour is not None:
        if hour <= 0:
            return format_response(False, message="工时必须大于 0")
        row["DR_HOUR"] = hour
    if project_id is not None:
        row["P_ID"] = project_id
    if summarize is not None:
        row["DR_SUMMARIZE"] = summarize
    if problem is not None:
        row["DR_PROBLEM"] = problem
    if arrange is not None:
        row["DR_ARRANGE"] = arrange

    if not row:
        return format_response(False, message="至少需要修改一个字段")

    try:
        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/save",
                json={
                    "head": {"module": "sc_dailyreport"},
                    "data": [{
                        "action": "edit",
                        "rows": [{
                            "keyVal": dr_id,
                            "row": row
                        }]
                    }]
                },
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, message="日报编辑成功")
            return format_response(False, message=result.get("message", "编辑失败"))
    except Exception as e:
        return format_response(False, message=f"编辑日报异常: {str(e)}")

@mcp.tool()
async def submit_leave(leave_type: str, start: str, end: str, hours: float, reason: str, affect: str = "") -> str:
    """提交请假申请

    Args:
        leave_type: 请假类型（如：事假、病假、年假、调休等）
        start: 开始时间，格式 YYYY-MM-DD HH:mm（如 2026-03-12 09:00）
        end: 结束时间，格式 YYYY-MM-DD HH:mm（如 2026-03-12 18:00）
        hours: 请假时长（小时），必须大于 0
        reason: 请假原因，不能为空
        affect: 工作影响说明（可选）

    Returns:
        JSON 格式：
        - success: 是否提交成功
        - message: 提交结果信息
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    # 输入验证
    if not leave_type:
        return format_response(False, message="请假类型不能为空")
    if hours <= 0:
        return format_response(False, message="请假时长必须大于 0")
    if not reason:
        return format_response(False, message="请假原因不能为空")

    try:
        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/save",
                json={"head": {"module": "sc_leave"}, "data": [{"action": "add", "rows": [{"row": {"L_TYPE": leave_type, "L_START": start, "L_END": end, "L_HOUR": hours, "L_REASON": reason, "L_AFFECT": affect, "L_STATUS": "10"}}]}]},
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, message="请假申请提交成功")
            return format_response(False, message=result.get("message", "提交失败"))
    except Exception as e:
        return format_response(False, message=f"提交请假异常: {str(e)}")

@mcp.tool()
async def submit_overtime(date: str, hours: float, reason: str) -> str:
    """提交加班申请

    Args:
        date: 加班日期，格式 YYYY-MM-DD（如 2026-03-12）
        hours: 加班时长（小时），必须大于 0
        reason: 加班原因，不能为空

    Returns:
        JSON 格式：
        - success: 是否提交成功
        - message: 提交结果信息
    """
    if not _session["uid"]:
        return format_response(False, message="未登录，请先调用 auto_login")

    # 输入验证
    if not date or len(date) != 10:
        return format_response(False, message="日期格式错误，应为 YYYY-MM-DD")
    if hours <= 0:
        return format_response(False, message="加班时长必须大于 0")
    if not reason:
        return format_response(False, message="加班原因不能为空")

    try:
        async with httpx.AsyncClient(cookies=_session["cookies"]) as client:
            resp = await client.post(
                f"{_session['base_url']}/api/sei/data/public/save",
                json={"head": {"module": "sc_overtime"}, "data": [{"action": "add", "rows": [{"row": {"O_DATE": date, "O_HOUR": hours, "O_REASON": reason, "O_STATUS": "10"}}]}]},
                headers={"x-requested-with": "XMLHttpRequest"}
            )
            if resp.status_code != 200:
                return handle_http_error(resp.status_code, resp.text)

            result = resp.json()
            if result.get("success"):
                return format_response(True, message="加班申请提交成功")
            return format_response(False, message=result.get("message", "提交失败"))
    except Exception as e:
        return format_response(False, message=f"提交加班异常: {str(e)}")

def main():
    import sys
    import asyncio

    # 从命令行参数获取用户名密码
    if len(sys.argv) >= 3:
        username = sys.argv[1]
        password = sys.argv[2]

        # 启动时自动登录
        async def auto_login_on_start():
            result = await auto_login(username, password)
            print(f"启动登录: {result}", file=sys.stderr)

        asyncio.run(auto_login_on_start())

    mcp.run()
