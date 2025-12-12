// pages/home/home.js
const app = getApp()

Page({
  data: {
    lockStatus: '未知',
    statusColor: '#999'
  },

  onLoad() {
    console.log('首页加载')
  },

  // 开锁
  handleUnlock() {
    wx.showLoading({ title: '发送指令...' })

    wx.request({
      url: `${app.globalData.apiBaseUrl}/unlock`,
      method: 'POST',
      data: {
        user_id: app.globalData.userId,
        source: '小程序'
      },
      success: (res) => {
        wx.hideLoading()
        if (res.data.code === 200) {
          wx.showToast({
            title: '开锁成功',
            icon: 'success'
          })
          this.setData({
            lockStatus: '已开锁',
            statusColor: '#1aad19'
          })
        } else {
          wx.showToast({
            title: res.data.message || '开锁失败',
            icon: 'error'
          })
        }
      },
      fail: (err) => {
        wx.hideLoading()
        wx.showModal({
          title: '网络错误',
          content: '无法连接到服务器，请检查网络或服务器地址',
          showCancel: false
        })
        console.error('请求失败:', err)
      }
    })
  },

  // 关锁
  handleLock() {
    wx.showLoading({ title: '发送指令...' })

    wx.request({
      url: `${app.globalData.apiBaseUrl}/lock`,
      method: 'POST',
      data: {
        user_id: app.globalData.userId,
        source: '小程序'
      },
      success: (res) => {
        wx.hideLoading()
        if (res.data.code === 200) {
          wx.showToast({
            title: '关锁成功',
            icon: 'success'
          })
          this.setData({
            lockStatus: '已关锁',
            statusColor: '#e64340'
          })
        } else {
          wx.showToast({
            title: res.data.message || '关锁失败',
            icon: 'error'
          })
        }
      },
      fail: (err) => {
        wx.hideLoading()
        wx.showModal({
          title: '网络错误',
          content: '无法连接到服务器',
          showCancel: false
        })
        console.error('请求失败:', err)
      }
    })
  },

  // 跳转到临时密钥页面
  goToShareKey() {
    wx.navigateTo({
      url: '/pages/sharekey/sharekey'
    })
  }
})
