<template>
    <Flash v-if="flash.show"/>
    <Navbar/>
    <main class="min-h-[calc(100vh-4rem)]">
        <RouterView/>
    </main>
    <footer class="border-t border-slate-200 bg-white">
        <div class="mx-auto flex max-w-7xl flex-col items-center justify-between gap-2 px-4 py-6 text-sm text-slate-500 sm:flex-row sm:px-6 lg:px-8">
            <p>Green Basket &middot; groceries for people and their agents</p>
            <p>Agents connect over MCP with a limited, revocable token.</p>
        </div>
    </footer>
</template>
<script>
    import { mapGetters } from 'vuex'
    import Navbar from './components/Navbar.vue'
    import Flash from './components/Flash.vue'
    export default {        
        name: "App",
        computed: {
            ...mapGetters(['flash'])
        },
        components: {
            Navbar,Flash
        },
    }
</script>