<template>
    <div>
        <div class="flex flex-col">
            <div class="w-full">
                <div class="card-pad mb-6">
                    <h1 class="page-title mb-4">Delete Account</h1>
                </div>
            </div>
            <div class="card-pad">
                <p class="max-w-3xl text-slate-600">
                    We're sorry to see you go! At Green Basket, we understand that circumstances may change, 
                    and you may need to delete your account. We're here to assist you with a hassle-free account deletion process. 
                    Before proceeding, we want to ensure that you are fully informed about the consequences of deleting your account:
                    You will no longer have access to exclusive offers, and discounts. You will need to create a new account if you wish to shop with us again in the future.
                    If you still wish to proceed with deleting your account, please click the button below.
                </p>
                <button type="button" @click="onDeleteRequest" class="btn-danger mt-6">
                    <svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor">
                        <path stroke-linecap="round" stroke-linejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" />
                    </svg>
                    Delete Account
                </button>
            </div>
        </div>
        <div v-show="toggleDelete" class="fixed inset-0 z-40 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm">
            <div class="card w-full max-w-md p-6 text-center">
                <h2 class="text-xl font-bold text-slate-800">Confirm account deletion</h2>
                <p class="mt-2 text-sm text-slate-600">This permanently deletes your account and cannot be undone. Any AI agent access you have given stops working.</p>
                <form @submit.prevent="onDelete($event)" class="mt-2">
                    <div class="mt-4 flex justify-center gap-3">
                        <input type="submit" class="btn-danger cursor-pointer" value="Delete">
                        <span @click="onDeleteRequest" class="btn-secondary cursor-pointer">Cancel</span>
                    </div>
                </form>
            </div>
        </div>
    </div>
</template>
<script>
    export default {
        data(){
            return {
                toggleDelete: false,
            }
        },
        methods: {
            onDeleteRequest(){
                this.toggleDelete=!this.toggleDelete
            },
            async onDelete(e){
                this.$store.dispatch('delete_user','customer')
            }
        },
    }
</script>