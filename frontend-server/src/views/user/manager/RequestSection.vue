<template>
    <div>
        <div class="flex flex-col">
            <div class="card-pad mb-6">
                <h1 class="page-title mb-4">Request Section</h1>
            </div>
        </div>
        <div class="mb-4 flex flex-col items-stretch justify-between gap-3 sm:flex-row sm:items-center">
            <div class="input-group my-2 w-full sm:w-80">
                <input placeholder="Find Your Request Here" type="search">
                <button type="button" aria-label="Search"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M9 3.5a5.5 5.5 0 100 11 5.5 5.5 0 000-11zM2 9a7 7 0 1112.452 4.391l3.328 3.329a.75.75 0 11-1.06 1.06l-3.329-3.328A7 7 0 012 9z" clip-rule="evenodd" /></svg></button>
            </div>
            <RouterLink :to="{name: 'manager_create_request'}" class="btn-primary">Make request</RouterLink>
        </div>
        <div class="overflow-x-auto">
            <div class="block w-full">
                <div class="overflow-hidden">
                    <table class="table-clean text-center">
                        <thead>
                            <tr>
                                <th scope="col">Date of Request</th>
                                <th scope="col">Request Type</th>
                                <th scope="col">Current Category</th>
                                <th scope="col">New Category</th>
                                <th scope="col">Request Status</th>
                                <th scope="col">Delete Request</th>
                            </tr>
                        </thead>
                        <tbody v-if="requests&&requests.length">
                            <tr v-for="request in requests_latest" :key="request.id" class="text-center">
                                <td class="whitespace-nowrap">{{ RequestedDate(request.request_date) }}</td>
                                <td class="whitespace-nowrap">{{ `${request.request_type} Category` }}</td>
                                <td class="whitespace-nowrap">{{ !request.old_category_name?'N/A':request.old_category_name }}</td>
                                <td class="whitespace-nowrap">{{ !request.new_category_name?'N/A':request.new_category_name }}</td>
                                <td class="whitespace-nowrap">{{ request.status }}</td>
                                <td class="whitespace-nowrap px-6 py-4 flex flex-row text-sm justify-center space-x-2">
                                    <span @click="onDeleteRequest($event,request.id)" class="btn-danger btn-sm cursor-pointer">Delete</span>
                                </td>
                            </tr>
                        </tbody>
                        <tbody v-else>
<tr><td colspan="99" class="!py-16 text-center">
<div class="flex flex-col items-center justify-center">
                            <img class="w-20 h-auto mx-auto opacity-70" src="../../../assets/empy-box.png" alt="empty box">
                            <h1 class="mt-2 text-center font-medium text-slate-500">No requests found.</h1>
                        </div>
</td></tr>
</tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</template>
<script>
import { mapGetters } from 'vuex'
import moment from 'moment'

    export default {
        computed: {
            ...mapGetters(['requests']),
            requests_latest(){
                return this.requests
            }
        },
        created(){
            this.$store.dispatch('get_manager_requests')
        },
        methods: {
            onDeleteRequest(e,id){
                this.$store.dispatch('delete_manager_request',id)
            },
            RequestedDate(date){
                let dateString=new Date(date).toISOString()
                let formatedDate= moment(dateString).format("DD/MM/YYYY")
                return formatedDate
            }
        }
    }
</script>