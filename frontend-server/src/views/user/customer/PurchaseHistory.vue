<template>
    <div>
        <div class="flex flex-col">
            <div class="card-pad mb-6">
                <h1 class="page-title mb-4">Purchase History</h1>
            </div>
            <div class="overflow-x-auto">
            <div class="block w-full">
                <div class="overflow-hidden">
                    <table class="table-clean text-center">
                        <thead>
                            <tr class="text-slate-600  uppercase">
                                <th scope="col">Purchased Date</th>
                                <th scope="col">Product Name</th>
                                <th scope="col">Category Name</th>
                                <th scope="col">Supplier Name</th>
                                <th scope="col">Qty.</th>
                                <th scope="col">Price</th>
                            </tr>
                        </thead>
                        <tbody v-if="orders&&orders.length">
                            <tr v-for="order in SortByLatestOrders" :key="order.id">
                                <td class="whitespace-nowrap">{{ PurchaseDate(order.order_date) }}</td>
                                <td class="whitespace-nowrap">{{ order.name }}</td>
                                <td class="whitespace-nowrap">{{ order.category }}</td>
                                <td class="whitespace-nowrap">{{ order.supplier }}</td>
                                <td class="whitespace-nowrap">{{ order.quantity }} {{ order.unit }}</td>
                                <td class="whitespace-nowrap">₹{{ (order.price).toFixed(2) }}</td>
                            </tr>
                        </tbody>
                        <tbody v-else>
<tr><td colspan="99" class="!py-16 text-center">
<div class="flex flex-col items-center justify-center">
                            <img class="w-20 h-auto mx-auto opacity-70" src="../../../assets/empy-box.png" alt="empty box">
                            <h1 class="mt-2 text-center font-medium text-slate-500">No categories found...</h1>
                        </div>
</td></tr>
</tbody>
                    </table>
                </div>
            </div>
        </div>
        </div>
    </div>
</template>
<script>
    import { mapGetters } from 'vuex'
    import moment from 'moment'
    export default {
        async created(){
            this.$store.dispatch('get_orders')
        },
        computed: {
            ...mapGetters(['orders']),
            SortByLatestOrders(){
                return this.orders.reverse()
            }
        },
        methods: {
            PurchaseDate(date){
                let dateString=new Date(date).toISOString()
                let formatedDate= moment(dateString).format("DD/MM/YYYY")
                return formatedDate
            }
        }
    }
</script>