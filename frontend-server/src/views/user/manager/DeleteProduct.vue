<template>
    <div class="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm">
            <div class="card w-full max-w-md p-6 text-center">
            <h2 class="mb-3 text-xl font-bold text-slate-800">Confirm Product Deletion</h2>
            <p class="my-1 text-sm text-slate-600">Are you sure you want to delete this product?</p>
            <p class="my-1 text-sm text-slate-600">This action is unrecoverable.</p>
            <div class="mt-6 flex justify-center gap-3">
                <span @click="submit" class="btn-danger cursor-pointer">Delete</span>
                <span @click="$emit('cancel',!toggleModal)" class="btn-secondary cursor-pointer">Cancel</span>
            </div>
        </div>
    </div>
</template>
<script>
    export default {
        props: {
            toggleModal: {
                type: Boolean,
                required: true
            },
            product_id: {
                type: String,
                required: true
            }
        },
        methods: {
            submit(){
                let id=this.product_id
                this.$store.dispatch('delete_product',id)
                this.$emit('afterDelete',!this.toggleModal)
            }
        }
    }
</script>