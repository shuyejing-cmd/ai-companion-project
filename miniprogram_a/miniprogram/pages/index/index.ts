// pages/index/index.ts

Page({
    data: {
      messageList: [
        { role: 'ai', content: '你好！我是你的AI情感伴侣“知音”，正在尝试连接...' },
      ],
      inputValue: '',
      scrollToView: '',
      isLoading: true,
    },
  
    onLoad() {
      this.loginAndConnect();
    },

    async loginAndConnect() {
      this.setData({ isLoading: true });
      try {
        const storedToken = wx.getStorageSync('accessToken');
        if (storedToken) {
          console.log("从缓存中找到了令牌，连接成功。");
          this.setData({
            messageList: [{ role: 'ai', content: '连接成功！有什么可以和你聊聊的吗？' }],
            isLoading: false
          });
          return;
        }

        console.log("缓存中无令牌，开始执行微信静默登录...");
        const res = await wx.login();
        
        if (res.code) {
          wx.request({
            url: 'http://127.0.0.1:8000/api/wx/login', // 【修正】使用您本地的服务器地址
            method: 'POST',
            data: { code: res.code },
            success: (loginRes: any) => {
              if (loginRes.statusCode === 200 && loginRes.data.access_token) {
                console.log("登录成功，从后端获取到新令牌。");
                wx.setStorageSync('accessToken', loginRes.data.access_token);
                this.setData({
                  messageList: [{ role: 'ai', content: '连接成功！有什么可以和你聊聊的吗？' }],
                  isLoading: false
                });
              } else {
                throw new Error(loginRes.data.detail || '后端登录失败');
              }
            },
            fail: (err) => {
              throw new Error(`请求后端登录接口失败: ${err.errMsg}`);
            }
          });
        } else {
          throw new Error(`微信登录失败: ${res.errMsg}`);
        }
      } catch (e: any) {
        console.error("登录连接流程出错:", e);
        this.setData({
          messageList: [{ role: 'ai', content: `连接失败了，错误信息：${e.message}` }],
          isLoading: false
        });
      }
    },

    onInput(e: WechatMiniprogram.Input) {
      this.setData({
        inputValue: e.detail.value
      });
    },

    // --- 【最终修正版 onSend 函数】 ---
    onSend() {
      const token = wx.getStorageSync('accessToken');
      const messageContent = this.data.inputValue.trim();

      if (!messageContent) return;
      if (!token) {
        wx.showToast({ title: '尚未登录，请稍后重试', icon: 'none' });
        return;
      }

      // 第1步: 在本地变量中准备好包含用户新消息的列表
      const userMessage = { role: 'user', content: messageContent };
      const updatedMessageList = [...this.data.messageList, userMessage];

      // 第2步: 立刻用这个准备好的列表去更新UI
      this.setData({
        messageList: updatedMessageList,
        inputValue: ''
      });
      this.scrollToBottom();

      // 第3步: 发起网络请求
      wx.request({
        url: 'http://127.0.0.1:8000/api/chat', // 【修正】使用您本地的服务器地址
        method: 'POST',
        timeout: 120000,
        data: {
          content: messageContent
        },
        header: {
          'Authorization': `Bearer ${token}`
        },
        success: (res: any) => {
          if (res.statusCode === 200) {
            const aiMessage = res.data as { role: 'ai'; content: string };
            
            // 第4步: 在刚才的本地变量基础上，添加AI的回复
            const finalMessageList = [...updatedMessageList, aiMessage];
            
            // 第5步: 用最终的、最完整的列表来更新UI
            this.setData({
              messageList: finalMessageList
            });

          } else {
            // 错误处理
            const errorMessage = { 
              role: 'ai', 
              content: `AI出小差了 (${res.statusCode}): ${res.data.detail || '未知错误'}`
            };
            const errorList = [...updatedMessageList, errorMessage];
            this.setData({ messageList: errorList });

            if (res.statusCode === 401) {
              wx.removeStorageSync('accessToken');
              wx.showToast({ title: '登录已过期，请重新打开小程序', icon: 'none' });
            }
          }
          this.scrollToBottom();
        },
        fail: (err) => {
          console.error('请求失败', err);
          const errorMessage = { role: 'ai', content: '哎呀，网络好像出了点小问题，请稍后再试。' };
          const errorList = [...updatedMessageList, errorMessage];
          this.setData({ messageList: errorList });
          this.scrollToBottom();
        }
      });
    },

    scrollToBottom() {
      wx.nextTick(() => {
        this.setData({
          scrollToView: 'bottom-anchor'
        });
      });
    }
});