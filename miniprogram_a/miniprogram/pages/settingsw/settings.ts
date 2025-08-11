// pages/settings/settings.ts

Page({
    data: {
      personas: [
        { id: 'persona-gentle-sister', name: '温柔姐姐', description: '耐心、温暖，善于倾听和鼓励。' },
        { id: 'persona-energetic-friend', name: '元气伙伴', description: '活泼、开朗，充满正能量和幽默感。' },
      ],
      currentPersonaId: '',
    },
  
    onLoad() {
      this.fetchUserSettings();
    },
  
    fetchUserSettings() {
      // 【核心改造】在使用时，直接从缓存获取
      const token = wx.getStorageSync('accessToken');
      if (!token) {
          wx.showToast({ title: '请先完成登录', icon: 'none' });
          return;
      }
      wx.request({
        url: 'http://127.0.0.1:8000/api/user/settings',
        method: 'GET',
        header: { 'Authorization': `Bearer ${token}` },
        success: (res: any) => {
          if (res.statusCode === 200) {
            this.setData({
              currentPersonaId: res.data.selected_persona_id
            });
          }
        }
      });
    },
  
    onPersonaChange(e: WechatMiniprogram.RadioGroupChange) {
      // 【核心改造】在使用时，直接从缓存获取
      const token = wx.getStorageSync('accessToken');
      if (!token) {
          wx.showToast({ title: '请先完成登录', icon: 'none' });
          return;
      }
  
      const newPersonaId = e.detail.value;
      this.setData({ currentPersonaId: newPersonaId });
  
      wx.request({
        url: 'http://127.0.0.1:8000/api/user/settings',
        method: 'POST',
        header: { 'Authorization': `Bearer ${token}` },
        data: { persona_id: newPersonaId },
        success: (res: any) => {
          if (res.statusCode === 200) {
            wx.showToast({ title: '人格切换成功！', icon: 'success' });
          } else {
            wx.showToast({ title: `切换失败: ${res.data.detail || '未知错误'}`, icon: 'none' });
          }
        }
      });
    }
  });