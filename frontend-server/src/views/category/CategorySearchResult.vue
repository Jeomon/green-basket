<template>
    <div class="page">
        <div class="mb-6">
            <h1 class="page-title">{{ query }}</h1>
            <p class="page-sub">{{ categoryBasedProducts ? categoryBasedProducts.length : 'No' }} {{ categoryBasedProducts && categoryBasedProducts.length===1 ? 'product' : 'products' }} in this category</p>
        </div>
        <div class="gap-8 lg:grid lg:grid-cols-[16rem_1fr]">
            <FilterSidebar :suppliers="productSuppliers" :origins="productOrigins" :query-params="queryParams" class="mb-6 lg:mb-0"/>
            <section class="min-w-0">
                <div v-if="filterBasedData&&filterBasedData.length" class="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 xl:grid-cols-4">
                    <Card v-for="product in filterBasedData" :key="product.id" :product="product"/>
                </div>
                <div v-else-if="categoryBasedProducts&&categoryBasedProducts.length" class="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 xl:grid-cols-4">
                    <Card v-for="product in categoryBasedProducts" :key="product.id" :product="product"/>
                </div>
                <div v-else class="card-pad py-20 text-center text-slate-500">No results found for "{{ query }}".</div>
            </section>
        </div>
    </div>
</template>
<script>
    import { mapGetters } from 'vuex'
    import Card from '@/components/Card.vue'
    import FilterSidebar from '@/components/FilterSidebar.vue'
    export default {
        data(){
            return {
                queryParams: {
                    suppliers: [],
                    origins: [],
                }
            }
        },
        computed: {
            ...mapGetters(['products']),
            query(){
                return this.$route.query.content
            },
            productSuppliers(){
                let suppliers=this.categoryBasedProducts.map(product=>product.supplier)
                return new Set(suppliers)
            },
            productOrigins(){
                let origins=this.categoryBasedProducts.map(product=>product.origin)
                return new Set(origins)
            },
            categoryBasedProducts(){
                if(this.query){
                    return this.products.filter(product=>{
                        let name=product.category.toLowerCase()
                        return name.includes(this.query.toLowerCase())
                    })
                }
                else{
                    this.$router.push({name: 'home'})
                    return []
                }
            },
            filterBasedData(){
                let products=this.productBasedData
                let suppliers=this.queryParams.suppliers
                let origins=this.queryParams.origins
                let filteredData=[]
                if(products){
                    products.map(product=>{
                        let supplierMatch=!suppliers.length||suppliers.includes(product.supplier)
                        let originMatch=!origins.length||origins.includes(product.origin)
                        if(supplierMatch&&originMatch){
                            filteredData.push(product)
                        }
                    })
                }
                return filteredData
            }
        },
        beforeCreate(){
            this.$store.dispatch('get_products')
        },
        components: {
            Card,FilterSidebar
        }
    }
</script>