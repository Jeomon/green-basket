<template>
    <aside class="fixed right-0 top-16 z-40 flex h-[calc(100vh-4rem)] w-full max-w-sm flex-col border-l border-slate-200 bg-white shadow-lift" aria-label="Basket">
        <div class="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <h1 class="text-lg font-bold text-slate-800">Your basket</h1>
            <span v-if="user&&cart&&cart.length" class="badge-slate">{{ cart.length }} {{ cart.length===1 ? 'item' : 'items' }}</span>
        </div>

        <div v-if="user" class="flex min-h-0 flex-1 flex-col">
            <template v-if="cart&&cart.length">
                <ul class="flex-1 divide-y divide-slate-200 overflow-y-auto px-5">
                    <li v-for="product in cart" :key="product.id" class="flex gap-3 py-4">
                        <img class="h-16 w-16 shrink-0 rounded-xl object-cover ring-1 ring-slate-200" :src="$api+'product/static/'+product.product_image" :alt="product.name">
                        <div class="min-w-0 flex-1">
                            <p class="truncate font-semibold text-slate-800">{{ product.name }}</p>
                            <p class="text-sm text-slate-500">{{ product.quantity }} {{ product.unit }}</p>
                            <p class="mt-0.5 font-semibold text-green-700">₹{{ (product.price*product.quantity).toFixed(2) }}</p>
                        </div>
                        <button type="button" @click="onRemove($event,product.id,product.name)" class="h-8 w-8 shrink-0 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600" :aria-label="'Remove '+product.name">
                            <svg class="mx-auto h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path class="pointer-events-none" d="M6.28 5.22a.75.75 0 00-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 101.06 1.06L10 11.06l3.72 3.72a.75.75 0 101.06-1.06L11.06 10l3.72-3.72a.75.75 0 00-1.06-1.06L10 8.94 6.28 5.22z" /></svg>
                        </button>
                    </li>
                </ul>
                <div class="space-y-1.5 border-t border-slate-200 bg-slate-50 px-5 py-4 text-sm">
                    <div class="flex justify-between text-slate-600"><span>Subtotal</span><span>₹{{ calculate.cost.toFixed(2) }}</span></div>
                    <div class="flex justify-between text-slate-600"><span>Delivery</span><span>₹0.00</span></div>
                    <div class="flex justify-between text-red-600"><span>Discount</span><span>-₹{{ calculate.discount.toFixed(2) }}</span></div>
                    <div class="flex justify-between border-t border-slate-200 pt-2 text-lg font-bold text-slate-800"><span>Total</span><span class="text-green-700">₹{{ calculate.amount.toFixed(2) }}</span></div>
                    <button type="button" @click="onOrder" class="btn-primary mt-3 w-full py-3 text-base">Buy now</button>
                </div>
            </template>
            <div v-else-if="afterpurchase" class="m-auto px-8 text-center">
                <svg class="mx-auto h-20 w-20 text-green-600" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path fill-rule="evenodd" d="M2.25 12c0-5.385 4.365-9.75 9.75-9.75s9.75 4.365 9.75 9.75-4.365 9.75-9.75 9.75S2.25 17.385 2.25 12zm13.36-1.814a.75.75 0 10-1.22-.872l-3.236 4.53L9.53 12.22a.75.75 0 00-1.06 1.06l2.25 2.25a.75.75 0 001.14-.094l3.75-5.25z" clip-rule="evenodd" /></svg>
                <h2 class="mt-3 text-xl font-bold text-slate-800">Thank you for choosing Green Basket</h2>
                <p class="mt-2 text-slate-500">We appreciate your purchase and look forward to serving you again soon.</p>
            </div>
            <div v-else class="m-auto px-8 text-center">
                <img class="mx-auto h-16 w-16 opacity-70" src="../assets/empty.svg" alt="">
                <h2 class="mt-3 font-semibold text-slate-600">Your basket is empty</h2>
                <p class="mt-1 text-sm text-slate-500">Add something fresh and it will show up here.</p>
            </div>
        </div>
        <div v-else class="m-auto px-8 text-center">
            <span class="mx-auto flex h-14 w-14 items-center justify-center rounded-full bg-slate-200 text-slate-500">
                <svg class="h-7 w-7" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.6" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M16.5 10.5V6.75a4.5 4.5 0 10-9 0v3.75m-.75 11.25h10.5a2.25 2.25 0 002.25-2.25v-6.75a2.25 2.25 0 00-2.25-2.25H6.75a2.25 2.25 0 00-2.25 2.25v6.75a2.25 2.25 0 002.25 2.25z" /></svg>
            </span>
            <h2 class="mt-3 font-semibold text-slate-600">Sign in to shop</h2>
            <p class="mt-1 text-sm text-slate-500">You need an account to fill a basket.</p>
        </div>
    </aside>
</template>
<script>
    import { mapGetters } from 'vuex'
    export default {
        data(){
            return {
                afterpurchase: false,
                timer: null
            }
        },
        computed: {
            ...mapGetters(['cart','user']),
            calculate(){
                let calculate={ cost: 0,discount: 0,amount: 0 }
                if(this.cart.length){  
                    for(let product of this.cart){
                        calculate.cost+=(product.price*product.quantity)
                        calculate.discount+=(product.price*product.quantity*(product.discount/100).toFixed(2))
                        calculate.amount=calculate.cost-calculate.discount
                    }
                }
                return calculate
            }
        },
        methods:{
            async onRemove(e,id,name){
                this.$store.dispatch('delete_cart',id)
                let message=`${name} removed from cart`
                this.$store.commit('flash',{'show': true,color:'red','message':message})
            },
            async onOrder(){
                this.$store.dispatch('place_order')
                this.afterpurchase=true
                this.timer=setTimeout(()=>{
                    this.afterpurchase=false
                },4000)
            }
        },
        beforeDestroy(){
           clearTimeout(this.timer)
        }
    }
</script>
