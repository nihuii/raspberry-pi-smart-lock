// app.js
App({
  globalData: {
    // 云端服务器地址 - 请修改为你的服务器地址
    apiBaseUrl: 'http://127.0.0.1:8000',

    // 用户信息（实际项目可对接微信登录）
    userId: 'admin' + Date.now()
  },

  onLaunch() {
    console.log('智能门锁小程序启动')
  }
})
