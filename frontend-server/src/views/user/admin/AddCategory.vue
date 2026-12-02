<template>
    <div class="px-1 py-2 sm:px-2">
        <div class="card mx-auto w-full max-w-4xl p-6 sm:p-8">
            <h1 class="page-title mb-4">Add Category</h1>
            <form class="w-full" @submit.prevent="submit">
                <div class="flex flex-wrap">
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label for="name" class="field-label">Name</label>
                        <input v-model="form.name" type="text" class="field" />
                        <p v-if="v$.form.name.$error" class="field-error">{{ v$.form.name.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label class="field-label">Consumable</label>
                        <select v-model="form.consumable" class="field cursor-pointer">
                            <option value="null" selected disabled>Select an option</option>
                            <option value="yes">Yes</option>
                            <option value="no">No</option>
                            <option value="depends">Depends</option>
                            <option value="n/a">N/A</option>
                        </select>
                        <p v-if="v$.form.consumable.$error" class="field-error">{{ v$.form.consumable.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full md:w-1/3 px-3 mb-6">
                        <label class="field-label">Vegetarian</label>
                        <select v-model="form.vegetarian" class="field cursor-pointer">
                            <option value="null" selected disabled>Select an option</option>
                            <option value="yes">Yes</option>
                            <option value="no">No</option>
                            <option value="depends">Depends</option>
                            <option value="n/a">N/A</option>
                        </select>
                        <p v-if="v$.form.vegetarian.$error" class="field-error">{{ v$.form.vegetarian.$errors[0].$message }}</p>
                    </div>
                    <div class="w-full px-3">
                        <input type="submit" class="btn-primary cursor-pointer" value="Add Category">
                    </div>
                </div>
            </form>
        </div>
    </div>
</template>
<script>
    import { helpers,required } from '@vuelidate/validators'
    import useVuelidate from '@vuelidate/core'
    import { mapGetters } from 'vuex'
    export default {
        data() {
            return {
                v$: useVuelidate(),
                form: {
                    name: null,
                    consumable: null,
                    vegetarian: null
                }
            }
        },
        validations: {
            form: {
                name: {
                    required :helpers.withMessage("This field is required",required)
                },
                consumable: {
                    required :helpers.withMessage("This field is required",required)
                },
                vegetarian: {
                    required :helpers.withMessage("This field is required",required)
                }
            }
        },        
        methods: {
            async submit(){
                let data=this.form
                let validate=await this.v$.$validate()
                if(validate){
                    this.$store.dispatch('add_category',data)
                    this.$router.push({name: 'admin_category_section'})
                }
            }
        }
    }
</script>
