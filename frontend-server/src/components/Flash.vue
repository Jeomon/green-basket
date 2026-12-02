<template>
    <div role="status" aria-live="polite" :class="['fixed left-1/2 top-20 z-50 flex w-fit max-w-[90vw] -translate-x-1/2 items-center gap-2 rounded-xl px-4 py-3 text-sm font-semibold text-white shadow-lift', tone]">
        <svg v-if="flash.color==='red'" class="h-5 w-5 shrink-0" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-8-5a.75.75 0 01.75.75v4.5a.75.75 0 01-1.5 0v-4.5A.75.75 0 0110 5zm0 10a1 1 0 100-2 1 1 0 000 2z" clip-rule="evenodd" /></svg>
        <svg v-else class="h-5 w-5 shrink-0" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.857-9.809a.75.75 0 00-1.214-.882l-3.483 4.79-1.88-1.88a.75.75 0 10-1.06 1.061l2.5 2.5a.75.75 0 001.137-.089l4-5.5z" clip-rule="evenodd" /></svg>
        <p>{{ flash.message }}</p>
    </div>
</template>
<script>
    import { mapGetters } from 'vuex'
    export default {
        data(){
            return {
                timer:null
            }
        },
        computed: {
            ...mapGetters(['flash']),
            // Spelled out so Tailwind's scanner finds the classes (a built `bg-${color}-600` would be purged).
            tone(){
                return this.flash.color==='red' ? 'bg-red-600' : 'bg-green-700'
            }
        },
        created(){
            this.timer=setTimeout(()=>{
                this.$store.commit('flash',{'show': false,'message':''})
            },3000)
        },
        beforeDestroy(){
            clearTimeout(this.timer)
        }
    }
</script>