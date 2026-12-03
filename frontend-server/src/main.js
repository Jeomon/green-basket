import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import store from './store'
import axios from 'axios'
import auth from './auth'
import { registerTools } from './webmcp'
import './registerServiceWorker'
import '../src/assets/style.css'

const API_URL=(process.env.VUE_APP_API_URL||'http://127.0.0.1:5000/').replace(/\/?$/,'/')
axios.defaults.baseURL=API_URL
axios.defaults.headers.common['Content-Type']='application/json'
axios.defaults.headers.common['Access-Control-Allow-Origin']=API_URL.replace(/\/$/,'')
axios.interceptors.request.use(config => {
    config.headers["Authentication-Token"] = auth.getToken()
    return config
})
const app=createApp(App)
app.config.globalProperties.$api=API_URL   // where the backend serves images and graphs from
app.use(store).use(router).mount('#app')
// WebMCP: offer the shopping tools to a browser agent if this tab has one switched on.
registerTools()
