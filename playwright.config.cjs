const { defineConfig, devices } = require('@playwright/test');
module.exports = defineConfig({
  testDir: './tests', testMatch: '**/*.spec.cjs', timeout: 30000, retries: 0, workers: 2,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {baseURL:'http://127.0.0.1:8765', trace:'retain-on-failure', screenshot:'only-on-failure'},
  projects:[{name:'desktop-chromium',use:{...devices['Desktop Chrome']}},{name:'mobile-chromium',use:{...devices['Pixel 7']}}],
  webServer:{command:'python -m http.server 8765 --bind 127.0.0.1 --directory site',url:'http://127.0.0.1:8765',reuseExistingServer:false}
});
