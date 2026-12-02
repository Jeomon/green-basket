<template>
    <div class="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-10">
        <div class="card w-full max-w-sm p-8">
            <h1 class="page-title mb-4">Reset Password</h1>
            <form @submit.prevent="submit" class="w-full max-w-lg">
                <div class="flex flex-wrap">
                    <div class="w-full mb-6">
                        <label for="password" class="field-label">New Password</label>
                        <input type="password" v-model="form.password" id="email" class="field"/>
                        <p v-if="v$.form.password.$error" class="field-error">{{ v$.form.password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full mb-4">
                        <label for="password" class="field-label">Confirm Password</label>
                        <input type="password" v-model="form.confirm_password" id="password" class="field"/>
                        <p v-if="v$.form.confirm_password.$error" class="field-error">{{ v$.form.confirm_password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full">
                        <input type="submit" value="Reset Password" class="btn-primary cursor-pointer">
                    </div>
                </div>
           </form>
        </div>
    </div>
</template>
<script>
    import { helpers,required } from '@vuelidate/validators'
    import useVuelidate from '@vuelidate/core'
    export default {
        data(){
            return {
                v$: useVuelidate(),
                form: {
                    password: null,
                    confirm_password: null,
                    auth_token:this.$route.params.auth_token,
                    verify_token:this.$route.params.verify_token,
                    hostname: window.location.hostname,
                    port: window.location.port
                }
            }
        },
        validations: {
            form: {
                password: {
                    required :helpers.withMessage("This field is required",required)
                },
                confirm_password: {
                    required :helpers.withMessage("This field is required",required)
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