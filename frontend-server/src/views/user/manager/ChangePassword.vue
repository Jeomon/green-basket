<template>
    <div class="px-1 py-2 sm:px-2">
        <div class="card mx-auto w-full max-w-sm p-6 sm:p-8">
            <h1 class="page-title mb-4">Change Password</h1>
            <form @submit.prevent="submit" class="w-full text-lg" method="post" action="/">
                <div class="flex flex-col">
                    <div class="w-full px-3 mb-6">
                        <label class="field-label">Current Password</label>
                        <input v-model="form.current_password" type="password" class="field"/>
                        <p v-if="v$.form.current_password.$error" class="field-error">{{ v$.form.current_password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full px-3 mb-6">
                        <label class="field-label">New Password</label>
                        <input v-model="form.new_password" type="password" class="field"/>
                        <p v-if="v$.form.new_password.$error" class="field-error">{{ v$.form.new_password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full px-3 mb-6">
                        <label class="field-label">Confirm Password</label>
                        <input v-model="form.confirm_password" type="password" class="field"/>
                        <p v-if="v$.form.confirm_password.$error" class="field-error">{{ v$.form.confirm_password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full px-3">
                        <input type="submit" class="btn-primary cursor-pointer"/>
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
                    current_password: null,
                    new_password: null,
                    confirm_password: null
                }
            }
        },
        validations: {
            form: {
                current_password: {
                    required :helpers.withMessage("This field is required",required)
                },
                new_password: {
                        required :helpers.withMessage("This field is required",required)
                },
                confirm_password: {
                        required :helpers.withMessage("This field is required",required)
                }
            }
        },
        methods: {
            async submit(){
                let data=this.form
                let validate=await this.v$.$validate()
                if(validate){
                    this.$store.dispatch('update_password_user',data)
                }
            }
        }
    }
</script>