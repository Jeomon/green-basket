<template>
    <div>
        <div class="flex flex-col">
            <div class="card-pad mb-6">
                <h1 class="page-title mb-4">Manager Approval</h1>
            </div>
            <div class="card overflow-x-auto">
                <div class="block w-full">
                    <div class="overflow-hidden">
                        <table class="table-clean">
                            <thead>
                                <tr class="text-center">
                                    <th scope="col">First Name</th>
                                    <th scope="col">Last Name</th>
                                    <th scope="col">Store Name</th>
                                    <th scope="col">Email Address</th>
                                    <th scope="col">Contact No.</th>
                                    <th scope="col">Pin Code</th>
                                    <th scope="col">Approval</th>
                                </tr>
                            </thead>
                            <tbody v-if="managers&&managers.length">
                                <tr v-for="manager in managers" :key="manager.id" class="text-center">
                                    <td class="whitespace-nowrap">{{ manager.first_name }}</td>
                                    <td class="whitespace-nowrap">{{ manager.last_name }}</td>
                                    <td class="whitespace-nowrap">{{ manager.first_name }} Store</td>
                                    <td class="whitespace-nowrap">{{ manager.email }}</td>
                                    <td class="whitespace-nowrap">{{ manager.mobile_no }}</td>
                                    <td class="whitespace-nowrap">{{ manager.pin_code }}</td>
                                    <td class="whitespace-nowrap">
                                        <span @click="onApproval($event,manager.email,true)" class="btn-primary btn-sm cursor-pointer">Allow</span>
                                        <span @click="onApproval($event,manager.email,false)" class="btn-danger btn-sm cursor-pointer">Deny</span>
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
    export default {
        methods: {
            onApproval(e,email,status){
                let hostname=window.location.hostname
                let port=window.location.port
                let data={email,status,hostname,port}
                this.$store.dispatch('manager_approval',data)
            }
        },
        computed: {
            ...mapGetters(['managers'])
        },
        created(){
            this.$store.dispatch('get_managers')
        }
    }
</script>