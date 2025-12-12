// pages/sharekey/sharekey.js
const app = getApp()

Page({
  data: {
    generatedKey: '',
    expireMinutes: 5,
    expireTime: '',
    hasKey: false
  },

  // 生成临时密钥
  generateKey() {
    wx.showLoading({ title: '生成中...' })

    wx.request({
      url: `${app.globalData.apiBaseUrl}/genkey`,
      method: 'POST',
      data: {
        user_id: app.globalData.userId,
        expire_minutes: this.data.expireMinutes
      },
      success: (res) => {
        wx.hideLoading()
        if (res.data.code === 200) {
          const expireDate = new Date(res.data.expire_time * 1000)
          this.setData({
            generatedKey: res.data.key,
            expireTime: expireDate.toLocaleString('zh-CN'),
            hasKey: true
          })
          wx.showToast({
            title: '密钥生成成功',
            icon: 'success'
          })
        } else {
          wx.showToast({
            title: res.data.message || '生成失败',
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

  // 复制密钥
  copyKey() {
    wx.setClipboardData({
      data: this.data.generatedKey,
      success: () => {
        wx.showToast({
          title: '密钥已复制',
          icon: 'success'
        })
      }
    })
  },

  // 分享密钥（微信好友）
  shareKey() {
    wx.showShareMenu({
      withShareTicket: true,
      menus: ['shareAppMessage']
    })
    wx.showToast({
      title: '请点击右上角分享',
      icon: 'none'
    })
  },

  // 设置有效期
  onExpireChange(e) {
    this.setData({
      expireMinutes: parseInt(e.detail.value)
    })
  },

  // 使用密钥开锁（访客使用）
  unlockWithKey() {
    const inputKey = this.data.inputKey || ''
    if (!inputKey) {
      wx.showToast({
        title: '请输入密钥',
        icon: 'none'
      })
      return
    }

    wx.showLoading({ title: '验证中...' })

    wx.request({
      url: `${app.globalData.apiBaseUrl}/unlock_with_key`,
      method: 'POST',
      data: {
        key: inputKey
      },
      success: (res) => {
        wx.hideLoading()
        if (res.data.code === 200) {
          wx.showToast({
            title: '开锁成功',
            icon: 'success'
          })
        } else {
          wx.showModal({
            title: '开锁失败',
            content: res.data.message,
            showCancel: false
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

  // 输入密钥
  onKeyInput(e) {
    this.setData({
      inputKey: e.detail.value
    })
  }
})
