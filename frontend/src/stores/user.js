import { defineStore } from 'pinia'

const TOKEN_KEY = 'diet_token'
const USER_ID_KEY = 'diet_user_id'
const NAME_KEY = 'diet_user_name'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: localStorage.getItem(TOKEN_KEY) || '',
    userId: Number(localStorage.getItem(USER_ID_KEY)) || null,
    userName: localStorage.getItem(NAME_KEY) || '刘同学'
  }),

  getters: {
    isLoggedIn: (state) => Boolean(state.token)
  },

  actions: {
    setAuth({ token, user_id, username }) {
      this.token = token
      this.userId = user_id
      if (username) this.userName = username
      localStorage.setItem(TOKEN_KEY, token)
      localStorage.setItem(USER_ID_KEY, String(user_id))
      localStorage.setItem(NAME_KEY, this.userName)
    },

    logout() {
      this.token = ''
      this.userId = null
      localStorage.removeItem(TOKEN_KEY)
      localStorage.removeItem(USER_ID_KEY)
      localStorage.removeItem(NAME_KEY)
    }
  }
})
