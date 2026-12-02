<template>
    <article class="card group flex h-full flex-col overflow-hidden transition hover:-translate-y-0.5 hover:shadow-lift">
        <RouterLink :to="{name: 'product',params: {id: product.id}}" class="relative block overflow-hidden bg-slate-200">
            <span v-if="product.inventory&&product.discount" class="badge absolute left-3 top-3 z-10 bg-green-600 text-white shadow-sm">{{ product.discount }}% off</span>
            <span v-else-if="!product.inventory" class="badge absolute left-3 top-3 z-10 bg-slate-700 text-white shadow-sm">Out of stock</span>
            <img :class="['h-44 w-full object-cover transition duration-300 group-hover:scale-105', {'grayscale opacity-70': !product.inventory}]" :src="$api+'product/static/'+product.product_image" :alt="product.name" loading="lazy">
        </RouterLink>

        <div class="flex flex-1 flex-col p-4">
            <div class="flex items-start justify-between gap-2">
                <h2 class="font-semibold leading-snug text-slate-800"><RouterLink :to="{name: 'product',params: {id: product.id}}" class="hover:text-green-700">{{ product.name }}</RouterLink></h2>
                <p class="flex shrink-0 items-center gap-0.5 text-sm font-medium text-slate-600"><svg class="h-4 w-4 text-amber-400" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10.868 2.884c-.321-.772-1.415-.772-1.736 0l-1.83 4.401-4.753.381c-.833.067-1.171 1.107-.536 1.651l3.62 3.102-1.106 4.637c-.194.813.691 1.456 1.405 1.02L10 15.591l4.069 2.485c.713.436 1.598-.207 1.404-1.02l-1.106-4.637 3.62-3.102c.635-.544.297-1.584-.536-1.65l-4.752-.382-1.831-4.401z" clip-rule="evenodd" /></svg>{{ product.rating }}</p>
            </div>

            <div class="mt-2 flex flex-wrap items-baseline gap-x-2">
                <template v-if="product.inventory">
                    <span class="text-xl font-bold text-green-700">₹{{ unitTotal.toFixed(2) }}</span>
                    <span v-if="product.discount" class="text-sm text-slate-400 line-through">₹{{ listTotal.toFixed(2) }}</span>
                    <span class="ml-auto whitespace-nowrap text-xs text-slate-500">per {{ form.quantity ? form.quantity+' ' : '' }}{{ product.unit }}</span>
                </template>
                <span v-else class="text-sm font-medium text-slate-500">Currently unavailable</span>
            </div>

            <form v-if="product.inventory" @submit.prevent="submit" class="mt-auto flex items-center gap-2 pt-4">
                <select v-model="form.quantity" class="field field-compact w-full" aria-label="Quantity">
                    <option value="0" disabled>Qty.</option>
                    <option v-for="qty in quantity_available" :key="qty" :value="qty">{{ qty }} {{ product.unit }}</option>
                </select>
                <button class="btn-primary btn-compact shrink-0 px-3.5" type="submit" aria-label="Add to basket"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.6" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 00-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 00-16.536-1.84M7.5 14.25L5.106 5.272M6 20.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm12.75 0a.75.75 0 11-1.5 0 .75.75 0 011.5 0z" /></svg><span class="hidden xl:inline">Add</span></button>
            </form>
            <button v-else disabled class="btn-secondary mt-auto w-full" type="button">Out of stock</button>
        </div>
    </article>
</template>
<script>
    import auth from '@/auth'
    import { mapGetters } from 'vuex'
    export default {
        data(){
            return {
               form: {
                id: this.product.id,
                quantity: 0,
               }
            }
        },
        props: {
            product: {
                type: Object,
                required: true
            }
        },
        computed: {
            ...mapGetters(['user']),
            listTotal(){
                return this.product.price*(this.form.quantity?this.form.quantity:1)
            },
            unitTotal(){
                return this.listTotal*(1-(this.product.discount/100))
            },
            quantity_available(){
                if(this.product.inventory<5){
                    return this.product.inventory
                }
                else{
                    return 5
                }
            }
        },
        methods: {
            async submit(){
                let role='customer'
                let user=this.user
                if(!auth.getToken()){
                    let message='Sign in required'
                    this.$router.push({name: 'customer_signin'})
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                if(user.role.toLowerCase()!=role){
                    let message='User with invalid role'
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                if(!this.form.quantity){
                    let message="Oops! 🛒 Forgot to set the quantity!"
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                let data=this.form
                this.$store.dispatch('add_cart',data)
                let message=`${this.product.name} added to cart`
                this.$store.commit('flash',{'show': true,color:'green','message':message})
                this.form.quantity=0
            }
        }
    }
</script>