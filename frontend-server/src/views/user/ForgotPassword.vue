<template>
    <div class="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-10">
        <div class="card w-full max-w-sm p-8">
            <h1 class="page-title mb-4">Forgot Password</h1>
            <p class=" bg-slate-200 p-3 rounded-md text-base mt-6 mb-4 font-medium w-full text-slate-500 leading-6">Enter your E-mail here and we'll send you a reset password mail.</p>
            <form @submit.prevent="submit" novalidate class="w-full max-w-md my-2">
                <div class="flex flex-wrap">
                    <div class="w-full mb-6">
                        <label for="email" class="field-label">Email</label>
                        <input type="email" v-model="form.email" id="email" class="field"/>
                        <p v-if="v$.form.email.$error" class="field-error">{{ v$.form.email.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full">
                        <input type="submit" value="Reset Password" class="btn-primary cursor-pointer">
                        <p class="my-2.5 text-slate-600 text-base font-medium">Back to  <RouterLink class="font-medium text-green-700 hover:underline" :to="{name: `${role}_signin`}">Sign In</RouterLink></p>
                    </div>
                </div>
           </form>
        </div>
    </div>
</template>
<script>
    import { helpers,required,email } from '@vuelidate/validators'
    import useVuelidate from '@vuelidate/core'
    export default {
        data(){
            return {
                v$: useVuelidate(),
                role:this.$route.path.split('/')[2],
                form: {
                    email: null,
                    hostname: window.location.hostname,
                    port: window.location.port
                }
            }
        },
        validations: {
            form: {
                email: {
                    required :helpers.withMessage("This field is required",required),
                    email: helpers.withMessage("invalid email",email)
                }
            }
        },
        methods: {
            async submit(){
                const data= this.form
                let validate=await this.v$.$validate()
                if(validate){
                    this.$store.dispatch('user_forgot_password',data)
                }
            }
        }
    }
</script>