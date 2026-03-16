import asyncio
import httpx

async def test():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://oa.sczlcq.com/api/sei/public/checkCode",
            json={"os": 0, "type": "webLogin"}
        )
        with open("captcha_sample.jpg", "wb") as f:
            f.write(resp.content)
        print(f"验证码已保存，大小: {len(resp.content)} 字节")

asyncio.run(test())
