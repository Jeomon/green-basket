<template>
    <div class="px-1 py-2 sm:px-2">
        <div class="card mx-auto w-full max-w-4xl p-6 sm:p-8">
            <h1 class="page-title mb-4">Update Profile</h1>
            <form @submit.prevent="submit" class="w-full text-lg" method="post" enctype="multipart/form-data" action="/">  
                <div class="flex flex-wrap">
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label class="field-label">First Name</label>
                        <input v-model="form.first_name" type="text" class="field"/>
                    </div>
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label class="field-label">Last Name</label>
                        <input v-model="form.last_name" type="text" class="field"/>
                    </div>
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label class="field-label">Profile Picture</label>
                        <input type="file" @change="imageLoader($event)" accept="image/*" class="field"/>
                    </div>
                    <div class="w-full md:w-1/4 mb-2 px-3">
                        <label class="field-label">Gender</label>
                        <ul class="mt-3 flex flex-row gap-4 text-sm font-medium text-slate-600">
                            <li class="flex items-center gap-1.5"><input class="h-4 w-4 border-slate-300 text-green-600 focus:ring-green-600" id="gender-0" v-model="form.gender" name="gender" type="radio" value="male"> <label for="gender-0">Male</label></li>
                            <li class="flex items-center gap-1.5"><input class="h-4 w-4 border-slate-300 text-green-600 focus:ring-green-600" id="gender-1" v-model="form.gender" name="gender" type="radio" value="female"> <label for="gender-1">Female</label></li>
                        </ul>
                    </div>
                    <div class="w-full md:w-1/4 px-3 mb-6">
                        <label class="field-label">Pin Code</label>
                        <input v-model.number="form.pin_code" type="text" class="field"/>
                    </div>
                    <div class="w-full md:w-1/4 px-3 mb-6">
                        <label class="field-label">Date of Birth</label>
                        <input v-model="form.dob" type="date" class="field"/>
                    </div>
                    <div class="w-full md:w-1/4 px-3 mb-6">
                        <label class="field-label">Mobile No.</label>
                        <input v-model.number="form.mobile_no" type="text" class="field"/>
                    </div>
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label class="field-label">E-mail</label>
                        <input v-model="form.email" type="email" class="field"/>
                    </div>
                    <div class="w-full md:w-2/3 px-3 mb-6">
                        <label class="field-label">Address</label>
                        <input v-model="form.address" type="text" class="field"/>
                    </div>        
                    <div class="w-full px-3">
                        <input type="submit" value="Edit Profile" class="btn-primary cursor-pointer"/>
                    </div>
                </div>
            </form>
        </div>
    </div>
</template>
<script>
    import { mapGetters } from 'vuex'
    export default {
        data(){
            return {
                form: {
                    first_name: null,
                    last_name: null,
                    profile_image: null,
                    gender: null,
                    dob: null,
                    address: null,
                    mobile_no: null,
                    pin_code: null,
                    email: null
                }
            }
        },
        computed: {
            ...mapGetters(['user'])
        },
        mounted(){
            this.form={
                first_name: this.user.first_name,
                last_name: this.user.last_name,
                profile_image: null,
                gender: this.user.gender,
                dob: this.user.dob,
                address: this.user.address,
                mobile_no: this.user.mobile_no,
                pin_code: this.user.pin_code,
                email: this.user.email
            }
        },
        methods: {
            imageLoader(e){
                if(e.target.files.length){
                    let reader=new FileReader()
                    reader.readAsDataURL(e.target.files[0])
                    reader.onload=()=>{
                        this.form.profile_image=reader.result.split(',').at(1)
                    }
                    reader.onerror=()=>{
                        console.log("Error in the image encoding process to base64")
                    }
                }
            },
            async submit(){
                let data=this.form
                let role='manager'
                this.$store.dispatch('update_user',{'data':data,'role':role})
                this.form={
                    first_name: data.first_name,
                    last_name: data.last_name,
                    profile_image: null,
                    gender: data.gender,
                    dob: data.dob,
                    address: data.address,
                    mobile_no: data.mobile_no,
                    pin_code: data.pin_code,
                    email: data.email
                }
            }
        }
    }
</script>