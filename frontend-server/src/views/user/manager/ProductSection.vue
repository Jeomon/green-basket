<template>
    <div>
        <div class="flex flex-col">
            <div class="card-pad mb-6">
                <h1 class="page-title mb-4">Product Section</h1>
            </div>
        </div>
        <div class="mb-4 flex flex-col items-stretch justify-between gap-3 sm:flex-row sm:items-center">
            <div class="input-group my-2 w-full sm:w-80">
                <input @keyup="onTyping" placeholder="Find Product Here" type="search" name="product">
                <button type="button" aria-label="Search"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z" clip-rule="evenodd" /></svg></button>
            </div>
            <RouterLink :to="{name: 'manager_add_product'}" class="btn-primary">Add Product</RouterLink>
        </div>
        <div class="overflow-x-auto">
            <div class="block w-full">
                <div class="overflow-hidden">
                    <table class="table-clean text-center">
                        <thead>
                            <tr>
                                <th scope="col">Name</th>
                                <th scope="col">Category</th>
                                <th scope="col">Stock</th>
                                <th scope="col">Price</th>
                                <th scope="col">Discount</th>
                                <th scope="col">Update</th>
                                <th scope="col">Delete</th>
                            </tr>
                        </thead>
                        <tbody v-if="manager_products&&manager_products.length">
                            <tr v-for="product in manager_products" :key="product.id">
                                <td class="whitespace-nowrap">{{ product.name }}</td>
                                <td class="whitespace-nowrap">{{ product.category }}</td>
                                <td v-if="product.inventory>=50" class="whitespace-nowrap font-semibold text-green-700">{{ product.inventory }} {{ product.unit }}</td>
                                <td v-else-if="product.inventory>=25" class="whitespace-nowrap font-semibold text-amber-700">{{ product.inventory }} {{ product.unit }}</td>
                                <td v-else class="whitespace-nowrap font-semibold text-red-600">{{ product.inventory }} {{ product.unit }}</td>
                                <td class="whitespace-nowrap">₹ {{ product.price }}</td>
                                <td class="whitespace-nowrap">{{ product.discount }} %</td>
                                <td class="whitespace-nowrap">
                                    <RouterLink :to="{name: 'manager_update_product',params: {id: product.id}}" class="btn-primary btn-sm">Update</RouterLink>
                                </td>
                                <td class="whitespace-nowrap">
                                    <span @click="onDelete($event,product.id)" class="btn-danger btn-sm cursor-pointer">Delete</span>
                                </td>
                            </tr>
                        </tbody>
                        <tbody v-else>
<tr><td colspan="99" class="!py-16 text-center">
<div class="flex flex-col items-center justify-center">
                            <img class="w-20 h-auto mx-auto opacity-70" src="../../../assets/empy-box.png" alt="empty box">
                            <h1 class="mt-2 text-center font-medium text-slate-500">No products found...</h1>
                        </div>
</td></tr>
</tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
    <DeleteProduct v-if="toggleModal" @afterDelete="onAfterDelete" @cancel="onCancel" :toggleModal="toggleModal" :product_id="product_id"/>
</template>
<script>
    import { mapGetters } from 'vuex'
    export default {
        data(){
            return {
                toggleModal: false,
                product_id: null
            }
        },
        computed: {
            ...mapGetters(['manager_products'])
        },
        methods: {
            onDelete(e,id){
                this.toggleModal =!this.togglModal,
                this.product_id=id
            },
            onCancel(value){
                this.toggleModal =value
            },
            onAfterDelete(value){
                this.toggleModal = value
            },
            onTyping(e){
                let search_content=e.target.value
                this.$store.commit('product_search',search_content)
            }
        },
        async created(){
            this.$store.dispatch('get_manager_products')
        },
        components: {
            DeleteProduct: require('../manager/DeleteProduct.vue').default
        }
    }
</script>