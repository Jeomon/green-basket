<template>
    <div class="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm" role="dialog" aria-modal="true">
        <div class="card max-h-[85vh] w-full max-w-xl overflow-y-auto p-8 text-center shadow-lift">
            <div v-if="notify.role=='manager'">
                <span class="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-amber-100 text-amber-700">
                    <svg class="h-7 w-7" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M12 6v6h4.5m4.5 0a9 9 0 11-18 0 9 9 0 0118 0z" /></svg>
                </span>
                <h1 class="text-2xl font-bold text-slate-800">Manager account under review</h1>
                <h2 class="mt-1 font-medium text-slate-500">Welcome to Green Basket</h2>
                <div class="mt-4 space-y-3 text-left text-slate-600">
                    <p>Thank you for registering as a manager. Your sign-up request is with our administrative team. Once approved you will have full access to the manager portal.</p>
                    <p>You will get an email at the address you registered with as soon as your account is verified.</p>
                    <p>If you have any questions, please reach out to our support team.</p>
                </div>
            </div>
            <div v-if="notify.role=='customer'">
                <span class="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-full bg-green-100 text-green-700">
                    <svg class="h-7 w-7" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.8" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M21.75 6.75v10.5a2.25 2.25 0 01-2.25 2.25h-15a2.25 2.25 0 01-2.25-2.25V6.75m19.5 0A2.25 2.25 0 0019.5 4.5h-15a2.25 2.25 0 00-2.25 2.25m19.5 0v.243a2.25 2.25 0 01-1.07 1.916l-7.5 4.615a2.25 2.25 0 01-2.36 0L3.32 8.91a2.25 2.25 0 01-1.07-1.916V6.75" /></svg>
                </span>
                <h1 class="text-2xl font-bold text-slate-800">Almost ready to shop</h1>
                <h2 class="mt-1 font-medium text-slate-500">Welcome to Green Basket</h2>
                <div class="mt-4 space-y-3 text-left text-slate-600">
                    <p>We have sent a verification email to your inbox. Tap the link inside to start filling your basket.</p>
                    <p>If you do not see it, check your spam folder.</p>
                </div>
            </div>
            <button type="button" @click="onDisable" class="btn-primary mt-6">Back to home</button>
        </div>
    </div>
</template>
<script>
    import { mapGetters } from 'vuex'
    export default {
        computed: {
            ...mapGetters(['notify'])
        },
        methods: {
            onDisable(){
                this.$store.commit('notify',{'show':false,'role':''})
            }
        }
    }
</script>