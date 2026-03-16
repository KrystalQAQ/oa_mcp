const https = require('https');
const crypto = require('crypto');
const fs = require('fs');

const BASE_URL = 'oa.sczlcq.com';
let cookies = '';

// 1. 获取验证码
function getCaptcha() {
  return new Promise((resolve, reject) => {
    const options = {
      hostname: BASE_URL,
      path: '/api/sei/public/checkCode',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json;charset=UTF-8',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      }
    };

    const req = https.request(options, (res) => {
      // 保存Cookie
      if (res.headers['set-cookie']) {
        cookies = res.headers['set-cookie'].map(c => c.split(';')[0]).join('; ');
      }

      let data = [];
      res.on('data', chunk => data.push(chunk));
      res.on('end', () => {
        fs.writeFileSync('captcha.png', Buffer.concat(data));
        console.log('验证码已保存到 captcha.png');
        resolve();
      });
    });

    req.on('error', reject);
    req.write(JSON.stringify({os: 0, type: 'webLogin'}));
    req.end();
  });
}

// 2. MD5加密密码
function md5(text) {
  return crypto.createHash('md5').update(text).digest('hex');
}

// 3. 登录
function login(username, password, captcha) {
  return new Promise((resolve, reject) => {
    const postData = JSON.stringify({
      os: 0,
      passport: username,
      password: md5(password),
      checkcode: captcha,
      type: 'webLogin'
    });

    const options = {
      hostname: BASE_URL,
      path: '/api/sei/public/login',
      method: 'POST',
      headers: {
        'Content-Type': 'application/json;charset=UTF-8',
        'Cookie': cookies,
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
      }
    };

    const req = https.request(options, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        const result = JSON.parse(data);
        console.log('登录结果:', result);
        resolve(result);
      });
    });

    req.on('error', reject);
    req.write(postData);
    req.end();
  });
}

// 主流程
async function main() {
  await getCaptcha();

  const readline = require('readline').createInterface({
    input: process.stdin,
    output: process.stdout
  });

  readline.question('请查看 captcha.png 并输入验证码: ', async (captcha) => {
    readline.question('用户名: ', async (username) => {
      readline.question('密码: ', async (password) => {
        await login(username, password, captcha);
        readline.close();
      });
    });
  });
}

main();
