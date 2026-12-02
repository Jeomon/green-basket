<template>
    <nav ref="nav" class="sticky top-0 z-30 h-16 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div class="mx-auto flex h-full max-w-7xl items-center gap-3 px-4 sm:px-6 lg:px-8">
            <RouterLink class="flex shrink-0 items-center gap-2.5" :to="{name: 'home'}">
                <img class="h-9 w-9" src="../assets/logo.svg" alt="">
                <span class="hidden text-lg font-bold tracking-tight text-slate-800 sm:block">Green<span class="text-green-600">Basket</span></span>
            </RouterLink>

            <!-- category menu and search -->
            <div class="relative mx-auto flex min-w-0 flex-1 justify-center">
                <div class="flex w-full max-w-xl items-stretch rounded-xl bg-slate-100 ring-1 ring-inset ring-slate-300 focus-within:bg-white focus-within:ring-2 focus-within:ring-green-600">
                    <div class="relative">
                        <button type="button" @click="onCategoryMenu" class="flex h-full items-center gap-1 rounded-l-xl px-3 text-sm font-medium text-slate-600 hover:text-green-700" aria-label="Categories">
                            <span class="hidden sm:inline">Categories</span>
                            <svg class="h-4 w-4" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M5.23 7.21a.75.75 0 011.06.02L10 11.168l3.71-3.938a.75.75 0 111.08 1.04l-4.25 4.5a.75.75 0 01-1.08 0l-4.25-4.5a.75.75 0 01.02-1.06z" clip-rule="evenodd" /></svg>
                        </button>
                        <div v-show="toggleCategoryMenu" class="card absolute left-0 top-12 z-40 w-52 p-2 shadow-lift">
                            <template v-if="categories&&categories.length">
                                <RouterLink @click="toggleCategoryMenu=false" v-for="category in categories" :key="category.id" :to="{name: 'category_search', query: {content: category.name}}" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50 hover:text-green-800">{{ category.name }}</RouterLink>
                            </template>
                            <span v-else class="block px-3 py-2 text-sm text-slate-500">No categories found</span>
                        </div>
                    </div>
                    <form @submit.prevent="onSearch" class="flex min-w-0 flex-1 items-center">
                        <input v-model="content" @keyup="onTyping" class="min-w-0 flex-1 bg-transparent px-2 py-2.5 text-sm text-slate-800 outline-none placeholder:text-slate-400" type="search" placeholder="Search groceries" id="search" autocomplete="off">
                        <button class="flex h-full items-center rounded-r-xl px-3 text-slate-500 hover:text-green-700" type="submit" aria-label="Search">
                            <svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z" clip-rule="evenodd" /></svg>
                        </button>
                    </form>
                </div>
                <!-- live suggestions -->
                <div v-show="showSearchPanel" class="card absolute left-1/2 top-12 z-40 w-full max-w-xl -translate-x-1/2 p-2 shadow-lift">
                    <template v-if="searchPanelContent&&searchPanelContent.length">
                        <RouterLink v-for="product in searchPanelContent" :key="product.id" @click="content=null;searchPanelContent=null;showSearchPanel=false" :to="{name: 'product', params: { id: product.id }}" class="flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50">
                            <span>{{ product.name }}</span>
                            <span v-if="product.discount" class="badge-green">{{ product.discount }}% off</span>
                        </RouterLink>
                    </template>
                    <span v-else class="block px-3 py-2 text-sm text-slate-500">No results found</span>
                </div>
            </div>

            <!-- signed out -->
            <div v-if="!user" class="hidden shrink-0 items-center gap-1 md:flex">
                <div class="relative">
                    <button type="button" @click="onSignIn" class="btn-ghost">Sign in</button>
                    <div v-show="toggleSignIn" class="card absolute right-0 top-11 z-40 w-40 p-2 shadow-lift">
                        <RouterLink @click="toggleSignIn=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'customer_signin'}">As a customer</RouterLink>
                        <RouterLink @click="toggleSignIn=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'manager_signin'}">As a manager</RouterLink>
                    </div>
                </div>
                <div class="relative">
                    <button type="button" @click="onSignUp" class="btn-primary">Sign up</button>
                    <div v-show="toggleSignUp" class="card absolute right-0 top-11 z-40 w-40 p-2 shadow-lift">
                        <RouterLink @click="toggleSignUp=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'customer_signup'}">As a customer</RouterLink>
                        <RouterLink @click="toggleSignUp=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'manager_signup'}">As a manager</RouterLink>
                    </div>
                </div>
            </div>

            <!-- signed in -->
            <div v-else class="relative hidden shrink-0 sm:block">
                <button type="button" @click="onUserMenu" class="flex items-center gap-2 rounded-xl py-1 pl-1 pr-3 hover:bg-slate-100">
                    <img class="h-8 w-8 rounded-full object-cover ring-2 ring-white" :src="$api+'user/static/'+user.profile_image" alt="">
                    <span class="hidden text-sm font-semibold text-slate-700 md:block">{{ user.first_name }}</span>
                </button>
                <div v-show="toggleUserMenu" class="card absolute right-0 top-12 z-40 w-56 p-2 shadow-lift">
                    <p class="px-3 pb-2 pt-1 text-xs font-semibold uppercase tracking-wide text-slate-400">{{ user.first_name }} {{ user.last_name }} &middot; {{ user.role }}</p>
                    <RouterLink @click="toggleUserMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: `${user.role.toLowerCase()}_update_profile`}">My dashboard</RouterLink>
                    <RouterLink v-if="user.role.toLowerCase()==='customer'" @click="toggleUserMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'customer_agents'}">AI agents</RouterLink>
                    <RouterLink @click="toggleUserMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: `${user.role.toLowerCase()}_change_password`}">Change password</RouterLink>
                    <RouterLink @click="toggleUserMenu=false" class="mt-1 block rounded-lg border-t border-slate-200 px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50" :to="{name: `${user.role.toLowerCase()}_signout`}">Sign out</RouterLink>
                </div>
            </div>

            <!-- basket -->
            <div class="relative shrink-0">
                <button type="button" @click="onCartMenu" class="relative rounded-xl p-2 text-slate-600 hover:bg-slate-100 hover:text-green-700" aria-label="Basket">
                    <svg class="h-6 w-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 00-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 00-16.536-1.84M7.5 14.25L5.106 5.272M6 20.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm12.75 0a.75.75 0 11-1.5 0 .75.75 0 011.5 0z" />
                    </svg>
                    <span v-if="user&&cart&&cart.length" class="absolute -right-0.5 -top-0.5 flex h-5 min-w-5 items-center justify-center rounded-full bg-green-600 px-1 text-xs font-bold text-white">{{ cart.length }}</span>
                </button>
            </div>

            <!-- small screens -->
            <div :class="['relative shrink-0', user ? 'sm:hidden' : 'md:hidden']">
                <button type="button" @click="onBreadcrumbMenu" class="rounded-xl p-2 text-slate-600 hover:bg-slate-100" aria-label="Menu">
                    <svg class="h-6 w-6" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M2 4.75A.75.75 0 012.75 4h14.5a.75.75 0 010 1.5H2.75A.75.75 0 012 4.75zM2 10a.75.75 0 01.75-.75h14.5a.75.75 0 010 1.5H2.75A.75.75 0 012 10zm0 5.25a.75.75 0 01.75-.75h14.5a.75.75 0 010 1.5H2.75a.75.75 0 01-.75-.75z" clip-rule="evenodd" /></svg>
                </button>
                <div v-show="toggleBreadcrumbMenu" class="card absolute right-0 top-12 z-40 w-56 p-2 shadow-lift">
                    <template v-if="!user">
                        <p class="px-3 pt-1 text-xs font-semibold uppercase tracking-wide text-slate-400">Customer</p>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'customer_signin'}">Sign in</RouterLink>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'customer_signup'}">Sign up</RouterLink>
                        <p class="px-3 pt-2 text-xs font-semibold uppercase tracking-wide text-slate-400">Manager</p>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'manager_signin'}">Sign in</RouterLink>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: 'manager_signup'}">Sign up</RouterLink>
                    </template>
                    <template v-else>
                        <p class="px-3 pt-1 text-xs font-semibold uppercase tracking-wide text-slate-400">{{ user.first_name }} {{ user.last_name }}</p>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: `${user.role.toLowerCase()}_update_profile`}">My dashboard</RouterLink>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-slate-700 hover:bg-green-50" :to="{name: `${user.role.toLowerCase()}_change_password`}">Change password</RouterLink>
                        <RouterLink @click="toggleBreadcrumbMenu=false" class="block rounded-lg px-3 py-2 text-sm font-medium text-red-600 hover:bg-red-50" :to="{name: `${user.role.toLowerCase()}_signout`}">Sign out</RouterLink>
                    </template>
                </div>
            </div>
        </div>
        <Cart v-show="toggleCartMenu"/>
    </nav>
</template>
<script>
    import { mapGetters } from 'vuex'
    import Cart from '../components/Cart.vue'
    import ProductSearchResult from '@/views/product/ProductSearchResult.vue'
    export default {
        data(){
            return {
                content:null,
                showSearchPanel:false,
                toggleBreadcrumbMenu: false,
                toggleUserMenu: false,
                toggleCategoryMenu: false,
                toggleCartMenu: false,
                toggleSignIn: false,
                toggleSignUp: false,
                searchPanelContent: null
                }
        },
        computed: {
            ...mapGetters(['user','cart','categories','products'])
        },
        beforeUnmount(){
            document.removeEventListener('click',this.onOutsideClick)
            document.removeEventListener('keydown',this.onKeydown)
        },
        async mounted(){
            document.addEventListener('click',this.onOutsideClick)
            document.addEventListener('keydown',this.onKeydown)
            if(this.categories){
                this.$store.dispatch('get_categories')
            }
            if(this.products){
                this.$store.dispatch('get_products')
            }
        },
        methods: {
            onTyping(e){
                let query=e.target.value
                if(query!=""&&query.match(/^[a-zA-Z ]+/)){
                    this.showSearchPanel=true
                    this.searchPanelContent=this.products.filter(product=>{
                        let name=product.name.toLowerCase()
                        return name.includes(query.toLowerCase())
                    })
                    let size=this.searchPanelContent.length<3?this.searchPanelContent.length:3
                    this.searchPanelContent=this.searchPanelContent.slice(0,size)
                }
                else{
                    this.showSearchPanel=false
                }
                if(!this.searchPanelContent){
                    this.showSearchPanel=false
                }
            },
            onSearch(){
                if(this.content){
                    this.$router.push({name: 'product_search', query: {content: this.content}})
                }
                this.showSearchPanel=false
                this.content=null
                this.searchPanelContent=null
            },
            // Only one menu is open at a time; the previous one closes when another opens.
            openOnly(name){
                const wasOpen=this[name]
                this.closeMenus()
                this[name]=!wasOpen
            },
            closeMenus(){
                this.toggleBreadcrumbMenu=false
                this.toggleUserMenu=false
                this.toggleCategoryMenu=false
                this.toggleCartMenu=false
                this.toggleSignIn=false
                this.toggleSignUp=false
                this.showSearchPanel=false
            },
            onOutsideClick(e){
                if(this.$refs.nav&&!this.$refs.nav.contains(e.target)){
                    this.closeMenus()
                }
            },
            onKeydown(e){
                if(e.key==='Escape'){
                    this.closeMenus()
                }
            },
            onBreadcrumbMenu(){
                this.openOnly('toggleBreadcrumbMenu')
            },
            async onCategoryMenu(){
                this.openOnly('toggleCategoryMenu')
            },
            onUserMenu(){
                this.openOnly('toggleUserMenu')
            },
            async onCartMenu(){
                this.openOnly('toggleCartMenu')
            },
            onSignIn(){
                this.openOnly('toggleSignIn')
            },
            onSignUp(){
                this.openOnly('toggleSignUp')
            }
        },
        components: {
            Cart,ProductSearchResult
        }
    }
</script>