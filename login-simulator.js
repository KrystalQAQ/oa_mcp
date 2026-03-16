const https = require('https');
const querystring = require('querystring');

// Configuration
const config = {
  host: 'oa.sczlcq.com',
  loginPath: '/login', // Update with actual path
  username: 'your_username',
  password: 'your_password'
};

// Make POST request
function login(username, password) {
  const postData = querystring.stringify({
    username: username,
    password: password
  });

  const options = {
    hostname: config.host,
    path: config.loginPath,
    method: 'POST',
    headers: {
      'Content-Type': 'application/x-www-form-urlencoded',
      'Content-Length': Buffer.byteLength(postData)
    }
  };

  const req = https.request(options, (res) => {
    console.log(`Status: ${res.statusCode}`);
    console.log(`Headers: ${JSON.stringify(res.headers)}`);

    let data = '';
    res.on('data', (chunk) => data += chunk);
    res.on('end', () => {
      console.log('Response:', data);
      // Extract session/token from response or cookies
      const cookies = res.headers['set-cookie'];
      if (cookies) console.log('Cookies:', cookies);
    });
  });

  req.on('error', (e) => console.error(`Error: ${e.message}`));
  req.write(postData);
  req.end();
}

login(config.username, config.password);
