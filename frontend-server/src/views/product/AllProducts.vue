<template>
    <div class="page">
        <div class="mb-6">
            <h1 class="page-title">All products</h1>
            <p class="page-sub">{{ productBasedData.length }} {{ productBasedData.length===1 ? 'product' : 'products' }}</p>
        </div>
        <div class="gap-8 lg:grid lg:grid-cols-[16rem_1fr]">
            <FilterSidebar :suppliers="productSuppliers" :origins="productOrigins" :query-params="queryParams" class="mb-6 lg:mb-0"/>
            <section class="min-w-0 space-y-5">
                <div class="flex flex-wrap gap-2">
                    <button v-for="(ribbon,index) of ribbonData" :key="index" type="button" @click="ribbonHandler(index)" :ref="`ribbon_${index}`" :class="[ribbonBtnTracker===index ? 'bg-green-600 text-white ring-green-600' : 'bg-white text-slate-600 ring-slate-300 hover:bg-green-50']" class="rounded-full px-3 py-1.5 text-sm font-medium ring-1 ring-inset transition">{{ ribbon }}</button>
                </div>
                <div v-if="ribbonBasedData&&ribbonBasedData.length" class="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 xl:grid-cols-4">
                    <Card v-for="product in ribbonBasedData" :key="product.id" :product="product"/>
                </div>
                <div v-else-if="filterBasedData&&filterBasedData.length" class="grid grid-cols-2 gap-4 sm:gap-6 md:grid-cols-3 xl:grid-cols-4">
                    <Card v-for="product in filterBasedData" :key="product.id" :product="product"/>
                </div>
                <div v-else class="card-pad py-20 text-center text-slate-500">No products match.</div>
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
                },
                ribbonBtnTracker:undefined,
                ribbonBtnName:undefined
            }
        },
        computed: {
            ...mapGetters(['products']),
            productBasedData(){
                return this.products
            },
            productSuppliers(){
                let suppliers=this.productBasedData.map(product=>product.supplier)
                return new Set(suppliers)
            },
            productOrigins(){
                let origins=this.productBasedData.map(product=>product.origin)
                return new Set(origins)
            },
            ribbonData(){
                let ribbon=['Latest Products','Discount','Rating','Price','In Stock']
                return ribbon
            },
            filterBasedData(){
                if(this.ribbonBtnTracker){
                    this.ribbonBtnTracker=undefined
                    this.ribbonBtnName=undefined
                }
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
            },
            ribbonBasedData(){
                let ribbonData=[]
                let originSelected=this.queryParams.origins.length
                let supplierSelected=this.queryParams.suppliers.length
                if(originSelected||supplierSelected){
                    return ribbonData
                }
                switch(this.ribbonBtnTracker){
                    case 0: {
                        ribbonData=this.productBasedData
                        break
                    }
                    case 1: {
                        ribbonData=this.productBasedData.toSorted((a,b)=>b.discount-a.discount)
                        break
                    }
                    case 2: {
                        ribbonData=this.productBasedData.toSorted((a,b)=>b.rating-a.rating)
                        break
                    }
                    case 3: {
                        ribbonData=this.productBasedData.toSorted((a,b)=>b.price-a.price)
                        break
                    }
                    case 4:{
                        ribbonData=this.productBasedData.filter(product=>product.inventory>0)
                    }
                    default: {
                        let btnName=this.ribbonBtnName
                        this.products.map(product=>{
                            if(product.origin==btnName||product.category==btnName){
                                ribbonData.push(product)
                            }
                        })
                    }
                }
                return ribbonData
            }

        },
        methods: {
            ribbonHandler(index){
                this.ribbonBtnTracker=index>11?undefined:index
                let ribbonName=this.$refs[`ribbon_${index}`][0].textContent
                this.ribbonBtnName=index>11?undefined:ribbonName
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