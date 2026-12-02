<template>
    <div>
        <!-- hero -->
        <section class="relative isolate overflow-hidden bg-green-900">
            <img class="absolute inset-0 -z-10 h-full w-full object-cover opacity-40" src="../assets/banner.jpg" alt="">
            <div class="absolute inset-0 -z-10 bg-gradient-to-r from-green-900 via-green-900/80 to-transparent"></div>
            <div class="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-24 lg:px-8 lg:py-28">
                <p class="badge bg-green-100/15 text-green-100 ring-1 ring-inset ring-green-100/30">Fresh groceries, delivered</p>
                <h1 class="mt-4 max-w-2xl text-4xl font-extrabold tracking-tight text-white sm:text-5xl">Fill your basket, or let an agent do it for you.</h1>
                <p class="mt-4 max-w-xl text-lg text-green-100">Get an extra 10% off your first purchase. Prefer to delegate? Give an AI agent a budget you control and review everything it buys.</p>
                <div class="mt-8 flex flex-wrap gap-3">
                    <RouterLink :to="{name: 'products'}" class="btn bg-white px-5 py-3 text-base text-green-800 shadow-sm hover:bg-green-50">Shop all products</RouterLink>
                    <RouterLink :to="{name: 'customer_agents'}" class="btn px-5 py-3 text-base text-white ring-1 ring-inset ring-white/40 hover:bg-white/10">Set up an AI agent</RouterLink>
                </div>
            </div>
        </section>

        <div class="page space-y-14">
            <section>
                <div class="mb-5 flex items-end justify-between">
                    <div>
                        <h2 class="page-title">Today's top deals</h2>
                        <p class="page-sub">Biggest discounts right now.</p>
                    </div>
                    <RouterLink :to="{name: 'products'}" class="text-sm font-semibold text-green-700 hover:text-green-800">View all &rarr;</RouterLink>
                </div>
                <div v-if="products_home&&products_home.length" class="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
                    <Card v-for="product in products_home" :key="product.id" :product="product"/>
                </div>
                <div v-else class="card-pad py-16 text-center text-slate-500">No products available yet.</div>
            </section>

            <section>
                <div class="mb-5 flex items-end justify-between">
                    <div>
                        <h2 class="page-title">Popular products</h2>
                        <p class="page-sub">Highest rated by shoppers.</p>
                    </div>
                    <RouterLink :to="{name: 'products'}" class="text-sm font-semibold text-green-700 hover:text-green-800">View all &rarr;</RouterLink>
                </div>
                <div v-if="products_based_on_rating_home&&products_based_on_rating_home.length" class="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
                    <Card v-for="product in products_based_on_rating_home" :key="product.id" :product="product"/>
                </div>
                <div v-else class="card-pad py-16 text-center text-slate-500">No products available yet.</div>
            </section>
        </div>
    </div>
    <Notify v-if="notify.show"/>
</template>
<script>
    import { mapGetters } from 'vuex'
    import Card from '../components/Card.vue'
    import Notify from '../components/Notify.vue'
    export default {
        computed: {
            ...mapGetters(['products_home','notify','products_based_on_rating_home'])
        },
        async mounted(){
            this.$store.dispatch('get_products')
        },
        components:{
            Card,Notify
        }
    }
</script>