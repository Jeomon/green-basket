<template>
    <div class="px-4 py-10">
        <div class="card mx-auto w-full max-w-xl p-6 sm:p-8">
            <h1 class="page-title mb-4">Sign Up<span class="text-base font-medium"> (Customer)</span></h1>
            <form @submit.prevent="submit" class="w-full max-w-xl mx-auto">
                <div class="flex flex-wrap">
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="firstname" class="field-label">First Name</label>
                        <input v-model="form.first_name" id="firstname" type="text" class="field"/>
                        <p v-if="v$.form.first_name.$error" class="field-error">{{ v$.form.first_name.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="lastname" class="field-label">Last Name</label>
                        <input v-model="form.last_name" id="lastname" type="text" class="field"/>
                        <p v-if="v$.form.last_name.$error" class="field-error">{{ v$.form.last_name.$errors[0].$message }}</p>
                    </div>
                    <div class="w-1/2 md:w-1/2 mb-2 md:px-1">
                        <label class="field-label">Gender</label>
                        <ul class="mt-3 flex flex-row gap-4 text-sm font-medium text-slate-600">
                            <li class="flex items-center gap-1.5"><input class="h-4 w-4 border-slate-300 text-green-600 focus:ring-green-600" id="gender-0" v-model="form.gender" name="gender" type="radio" value="male"> <label for="gender-0">Male</label></li>
                            <li class="flex items-center gap-1.5"><input class="h-4 w-4 border-slate-300 text-green-600 focus:ring-green-600" id="gender-1" v-model="form.gender" name="gender" type="radio" value="female"> <label for="gender-1">Female</label></li>
                        </ul>
                    </div>
                    <div class="w-1/2 md:w-1/2 mb-6 md:px-1">
                        <label for="dob" class="field-label">Date of Birth</label>
                        <input v-model="form.dob" type="date" id="dob" class="field"/>
                        <p v-if="v$.form.dob.$error" class="field-error">{{ v$.form.dob.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="address" class="field-label">Address</label>
                        <input v-model="form.address" type="text" id="address" class="field"/> 
                        <p v-if="v$.form.address.$error" class="field-error">{{ v$.form.address.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="mobile" class="field-label">Mobile No.</label>
                        <input v-model="form.mobile_no" id="mobile" type="text" class="field"/>
                        <p v-if="v$.form.mobile_no.$error" class="field-error">{{ v$.form.mobile_no.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="pincode" class="field-label">Pin code</label>
                        <input v-model="form.pin_code" type="text" id="pincode" class="field"/>
                        <p v-if="v$.form.pin_code.$error" class="field-error">{{ v$.form.pin_code.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="email" class="field-label">E-mail</label>
                        <input v-model="form.email" type="email" id="email" class="field"/>
                        <p v-if="v$.form.email.$error" class="field-error">{{ v$.form.email.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="password" class="field-label">Password</label>
                        <input v-model="form.password" type="password" id="password" class="field"/>
                        <p v-if="v$.form.password.$error" class="field-error">{{ v$.form.password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/2 mb-6 md:px-1">
                        <label for="confirm_password" class="field-label">Confirm Password</label>
                        <input v-model="form.confirm_password" type="password" id="confirm_password" class="field"/>
                        <p v-if="v$.form.confirm_password.$error" class="field-error">{{ v$.form.confirm_password.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:px-1 flex flex-row items-center gap-2">
                        <input v-model="isagreed" id="agreement" type="checkbox" class="h-4 w-4 shrink-0 rounded border-slate-300 text-green-600 focus:ring-green-600"/>
                        <label for="agreement" class="field-label">I agree to the terms and conditions</label>
                    </div>
                    <div class="w-full md:px-1 mb-4">
                        <p v-if="v$.isagreed.$error" class="field-error">{{ v$.isagreed.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:px-1">
                        <input type="submit" value="Sign Up" class="btn-primary cursor-pointer"/>
                        <p class="my-3 text-slate-600 text-base font-medium">Already have an account? 
                            <RouterLink class="font-medium text-green-700 hover:underline" :to="{name: 'customer_signin'}">Sign In</RouterLink>  now
                        </p>
                    </div>
                </div>
            </form>
        </div>
    </div>
</template>
<script>
    import { helpers,required,maxLength,email,numeric } from '@vuelidate/validators'
    import useVuelidate from '@vuelidate/core'
    export default {
        data(){
            return {
                v$: useVuelidate(),
                form: {
                    first_name: null,
                    last_name: null,
                    gender: null,
                    dob: null,
                    address: null,
                    mobile_no: null,
                    pin_code: null,
                    email: null,
                    password: null,
                    confirm_password: null,
                    hostname: window.location.hostname,
                    port: window.location.port
                },
                isagreed: false
            }
        },
        validations: {
            form: {
                    first_name: {
                        required :helpers.withMessage("This field is required",required)
                    },
                    last_name: {
                        required :helpers.withMessage("This field is required",required)
                    },
                    address: {
                        required :helpers.withMessage("This field is required",required)
                    },
                    dob: {
                        date :helpers.withMessage("Date of birth is wrong",value=>((new Date(value).getTime())-(new Date().getTime()))<0)
                    },
                    mobile_no: {
                        required :helpers.withMessage("This field is required",required),
                        numeric :helpers.withMessage("This field is require numbers",numeric),
                        maxLength :helpers.withMessage("This field requires 10 numbers.",maxLength(10))
                    },
                    pin_code: {
                        required :helpers.withMessage("This field is required",required),
                        numeric :helpers.withMessage("This field is require numbers",numeric),
                        maxLength :helpers.withMessage("This field requires 6 numbers.",maxLength(6))
                    },
                    email: {
                        required :helpers.withMessage("This field is required",required),
                        email: helpers.withMessage("invalid email",email)
                    },
                    password: {
                        required :helpers.withMessage("This field is required",required)
                    },
                    confirm_password: {
                        required :helpers.withMessage("This field is required",required)
                    }
            },
            isagreed: {
                isagreed: helpers.withMessage("Your acknowledgment to our terms is required.",value=>value)
            }
        },
        methods: {
            async submit(){
                const data= this.form
                let validate=await this.v$.$validate()
                let role='customer'
                if(validate){
                    this.$store.dispatch('user_signup',{'data':data,'role':role})
                    this.v$.$reset()
                }
            }
        }
    }
</script>