<template>
    <Dashboard>
        <template #menu>
            <div class="contents">
                <RouterLink :to="{name: 'admin_update_profile'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Update Profile</span>
                </RouterLink>
                <RouterLink :to="{name: 'admin_change_password'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Change Password</span>
                </RouterLink>
                <RouterLink :to="{name: 'admin_category_section'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span>Category Section</span>
                </RouterLink>
                <RouterLink :to="{name: 'admin_category_approval'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span class="flex items-center gap-2">
                        <span>Category Approval</span>
                        <span v-if="all_requests&&all_requests.length" class="h-2 w-2 rounded-full bg-red-500"></span>
                    </span>
                </RouterLink>
                <RouterLink :to="{name: 'admin_manager_approval'}" class="whitespace-nowrap rounded-xl px-3 py-2 text-sm font-medium text-slate-600 hover:bg-green-50 hover:text-green-800" active-class="!bg-green-100 !text-green-800">
                    <span class="flex items-center gap-2">
                        <span>Manager Approval</span>
                        <span v-if="managers&&managers.length" class="h-2 w-2 rounded-full bg-red-500"></span>
                    </span>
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
          ...mapGetters(['user','managers','all_requests'])
        },
        components: {
            Dashboard
        }
    }
</script>