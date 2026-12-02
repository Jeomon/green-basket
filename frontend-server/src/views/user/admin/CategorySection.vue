<template>
    <div>
        <div class="flex flex-col">
            <div class="card-pad mb-6">
                <h1 class="page-title mb-4">Category Section</h1>
            </div>
        </div>
        <div class="flex md:flex-row flex-col md:justify-between items-center space-y-2 mx-6">
            <div class="input-group my-2 w-full sm:w-80">
                <input @keyup="onTyping" placeholder="Find Category Here" type="search" name="category">
                <button type="button" aria-label="Search"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z" clip-rule="evenodd" /></svg></button>
            </div>
            <div class="flex flex-row items-center gap-1">
                <svg class="w-6 h-6" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
                    <path stroke-linecap="round" stroke-linejoin="round" d="M12 9v6m3-3H9m12 0a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>                            
                <RouterLink :to="{name: 'admin_add_category'}" class="btn-primary">Add Category</RouterLink>
            </div>
        </div>
        <div class="overflow-x-auto">
            <div class="block w-full">
                <div class="overflow-hidden">
                    <table class="table-clean text-center">
                        <thead>
                            <tr class="text-slate-600  uppercase">
                                <th scope="col">Category Name</th>
                                <th scope="col">Consumable</th>
                                <th scope="col">Vegetarian</th>
                                <th scope="col">Update Category</th>
                                <th scope="col">Delete Category</th>
                            </tr>
                        </thead>
                        <tbody v-if="categories&&categories.length">
                            <tr v-for="category in categories" :key="category.id" class="category border-b border-slate-400 font-medium text-base">
                                <td class="whitespace-nowrap">{{ category.name }}</td>
                                <td class="whitespace-nowrap">{{ category.consumable }}</td>
                                <td class="whitespace-nowrap">{{ category.vegetarian }}</td>
                                <td class="whitespace-nowrap">
                                    <RouterLink :to="{name: 'admin_update_category',params: {id: category.id}}" class="btn-primary btn-sm">Update</RouterLink>
                                </td>
                                <td class="whitespace-nowrap">
                                    <span @click="onDelete($event,category.id)" class="btn-danger btn-sm cursor-pointer">Delete</span>
                                </td>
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
    <DeleteCategory v-if="toggleModal" @afterDelete="onAfterDelete" @cancel="onCancel" :toggleModal="toggleModal" :category_id="category_id"/>
</template>
<script>
    import { mapGetters } from 'vuex'
    import DeleteCategory from './DeleteCategory.vue'
    export default {
        data(){
            return {
                toggleModal: false,
                category_id: null
            }
        },
        methods: {
            onDelete(e,id){
                this.toggleModal =!this.togglModal
                this.category_id=id
            },
            onCancel(value){
                this.toggleModal =value
            },
            onAfterDelete(value){
                this.toggleModal = value
            },
            onTyping(e){
                let search_content=e.target.value
                this.$store.commit('category_search',search_content)
            }
        },
        computed: {
            ...mapGetters(['categories'])
        },
        components: {
            DeleteCategory
        }
    }
</script>