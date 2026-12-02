<template>
    <div>
        <div class="flex flex-col">
            <div class="card-pad mb-6">
                <h1 class="page-title mb-4">Category Approval</h1>
            </div>
            <div class="card overflow-x-auto">
                <div class="block w-full">
                    <div class="overflow-hidden">
                        <table class="table-clean">
                            <thead>
                                <tr class="text-center">
                                    <th scope="col">Requested Date</th>
                                    <th scope="col">Manager Name</th>
                                    <th scope="col">Request Type</th>
                                    <th scope="col">Current Category</th>
                                    <th scope="col">New Category</th>
                                    <th scope="col">Approval</th>
                                </tr>
                            </thead>
                            <tbody v-if="all_requests&&all_requests.length">
                                <tr v-for="request in all_requests" :key="request.id" class="text-center">
                                    <td class="whitespace-nowrap">{{ RequestedDate(request.request_date) }}</td>
                                    <td class="whitespace-nowrap">{{ request.name }}</td>
                                    <td class="whitespace-nowrap">{{ request.request_type }}</td>
                                    <td class="whitespace-nowrap">{{ !request.old_category_name?'N/A':request.old_category_name }}</td>
                                    <td class="whitespace-nowrap">{{ !request.new_category_name?'N/A':request.new_category_name }}</td>
                                    <td class="whitespace-nowrap">
                                        <span @click="onApproval($event,request.id,'Approved')" class="btn-primary btn-sm cursor-pointer">Allow</span>
                                        <span @click="onApproval($event,request.id,'Rejected')" class="btn-danger btn-sm cursor-pointer">Deny</span>
                                    </td>
                                </tr>
                            </tbody>
                            <tbody v-else>
<tr><td colspan="99" class="!py-16 text-center">
<div class="flex flex-col items-center justify-center">
                                <img class="w-20 h-auto mx-auto opacity-70" src="../../../assets/empy-box.png" alt="empty box">
                                <h1 class="mt-2 text-center font-medium text-slate-500">No requests found...</h1>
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
        computed: {
            ...mapGetters(['all_requests'])
        },
        created(){
            this.$store.dispatch('get_all_requests')
        },
        methods: {
            onApproval(e,id,status){
                let data={'id': id, 'status': status}
                this.$store.dispatch('request_approval',data)
            },
            RequestedDate(date){
                let dateString=new Date(date).toISOString()
                let formatedDate= moment(dateString).format("DD/MM/YYYY")
                return formatedDate
            }
        }
    }
</script>