<template>
    <div class="flex min-h-[calc(100vh-4rem)] items-center justify-center px-4 py-10">
        <div class="card w-full max-w-sm p-8">
            <h1 class="page-title mb-4">Sign In<span class="text-base font-medium"> (Customer)</span></h1>
            <form @submit.prevent="submit" class="w-full max-w-lg">
                <div class="flex flex-wrap">
                    <div class="w-full mb-6">
                        <label for="email" class="field-label">Email</label>
                        <input type="email" v-model="form.email" id="email" class="field"/>
                        <p v-if="v$.form.email.$error" class="field-error">{{ v$.form.email.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full mb-4">
                        <label for="password" class="field-label">Password</label>
                        <input type="password" v-model="form.password" id="password" class="field"/>
                        <p v-if="v$.form.password.$error" class="field-error">{{ v$.form.password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full">
                        <div class="flex flex-row items-center gap-x-3">
                            <input type="submit" value="Sign In" class="btn-primary cursor-pointer">
                            <RouterLink class="text-base font-medium font-medium text-green-700 hover:underline" :to="{name: 'customer_forgot_password',query:{next: undefined}}">Forgot Password?</RouterLink>
                        </div>
                        <p class="my-2.5 text-slate-600 text-base font-medium">Don't have an account? 
                            <RouterLink class="font-medium text-green-700 hover:underline" :to="{name: 'customer_signup'}">Sign Up</RouterLink> now
                        </p>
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
                form: {
                    email: null,
                    password: null
                }
            }
        },
        validations: {
            form: {
                email: {
                    required :helpers.withMessage("This field is required",required),
                    email: helpers.withMessage("invalid email",email)
                },
                password: {
                    required :helpers.withMessage("This field is required",required)
                }
            }
        },
        methods: {
            async submit(){
                const data= this.form
                let validate=await this.v$.$validate()
                let next=this.$route.query.next
                if(validate){
                    this.$store.dispatch('user_signin',{'data':data,'role':'customer','next':next})
                }
            }
        }
    }
</script>