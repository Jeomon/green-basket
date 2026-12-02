<template>
    <div class="mx-auto flex w-full max-w-7xl flex-col gap-6 px-4 py-8 sm:px-6 lg:flex-row lg:px-8">
        <aside class="w-full shrink-0 lg:w-64">
            <div class="card p-5 lg:sticky lg:top-20">
                <div v-if="user" class="flex items-center gap-3 border-b border-slate-200 pb-4">
                    <img class="h-14 w-14 rounded-full object-cover ring-2 ring-green-100" :src="$api+'user/static/'+user.profile_image" alt="">
                    <div class="min-w-0">
                        <p class="text-xs text-slate-500">{{ wishMessage }}</p>
                        <p class="truncate font-semibold text-slate-800">{{ `${user.first_name} ${user.last_name}` }}</p>
                        <span class="badge-green mt-0.5 capitalize">{{ user.role }}</span>
                    </div>
                </div>
                <nav class="mt-3 flex gap-1 overflow-x-auto lg:flex-col lg:overflow-visible" aria-label="Dashboard">
                    <slot name="menu"></slot>
                </nav>
            </div>
        </aside>
        <section class="min-w-0 flex-1">
            <slot name="content"></slot>
        </section>
    </div>
</template>
<script>
    import { mapGetters } from 'vuex';
    export default{
        data(){
            return {
                hrs: new Date().getHours()
            }
        },
        computed: {
            ...mapGetters(['user']),
            wishMessage(){
                if(this.hrs<12){
                    return "Good Morning"
                }
                else if(this.hrs<16){
                    return "Good Afternoon"
                }
                else{
                    return "Good Evening"
                }
            }
        }
    }
</script>