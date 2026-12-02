<template>
    <Dashboard>
        <template #menu>
            <div class="contents">
                <RouterLink :to="{name: 'customer_update_profile'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Update Profile</span>
                </RouterLink>
                <RouterLink :to="{name: 'customer_change_password'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Change Password</span>
                </RouterLink>
                <RouterLink :to="{name: 'customer_purchase_history'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Purchase History</span>
                </RouterLink>
                <RouterLink :to="{name: 'customer_agents'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>AI Agents</span>
                </RouterLink>
                <RouterLink :to="{name: 'customer_delete_account'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Delete Account</span>
                </RouterLink>
            </div>
        </template>
        <template #content>
            <RouterView/>
        </template>
    </Dashboard>
</template>
<script>
    import Dashboard from '@/components/Dashboard.vue'
    import { mapGetters } from 'vuex'
    export default {
        computed: {
          ...mapGetters(['user'])
        },
        components: {
            Dashboard
        }
    }
</script>