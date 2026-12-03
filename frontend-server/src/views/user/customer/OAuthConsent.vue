<template>
    <div class="mx-auto max-w-xl px-4 py-10">
        <div class="card-pad">
            <p v-if="error" class="mb-4 rounded-xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700 ring-1 ring-inset ring-red-200" role="alert">{{ error }}</p>

            <template v-if="details">
                <h1 class="page-title">Connect {{ details.client_name }}</h1>
                <p class="page-sub">
                    {{ details.client_name }} wants to shop at Green Basket for you. Choose what it may do and how much it may spend.
                    You can take its access away at any time on the AI Agents page.
                </p>
                <p class="mt-2 text-xs text-slate-500">
                    App identity: {{ details.client_verified_by }} &middot; returns you to <code>{{ details.redirect_host }}</code>
                </p>

                <form @submit.prevent="decide(true)" class="mt-6 grid gap-4 sm:grid-cols-2">
                    <fieldset class="sm:col-span-2">
                        <legend class="field-label">What it may do</legend>
                        <label v-for="scope in details.scopes" :key="scope.name" class="flex cursor-pointer items-center gap-2 py-1 text-sm text-slate-700">
                            <input type="checkbox" :value="scope.name" v-model="form.scopes" class="h-4 w-4 rounded border-slate-300 text-green-600 focus:ring-green-600">
                            {{ scope.description }}
                            <span v-if="details.requested_scopes.includes(scope.name)" class="badge-slate">asked for</span>
                        </label>
                    </fieldset>
                    <div>
                        <label class="field-label" for="oc-order">Most it may spend in one order (&#8377;)</label>
                        <input id="oc-order" v-model.number="form.per_order_cap_inr" type="number" min="1" required class="field">
                    </div>
                    <div>
                        <label class="field-label" for="oc-total">Most it may spend in total (&#8377;)</label>
                        <input id="oc-total" v-model.number="form.total_cap_inr" type="number" min="1" required class="field">
                    </div>
                    <div>
                        <label class="field-label" for="oc-days">Access lasts (days)</label>
                        <input id="oc-days" v-model.number="days" type="number" min="1" max="90" required class="field">
                    </div>
                    <p class="text-xs text-slate-500 sm:col-span-2">Anything over these limits waits for your approval.</p>
                    <div class="flex gap-2 sm:col-span-2">
                        <button class="btn-primary" :disabled="busy">Allow</button>
                        <button type="button" @click="decide(false)" class="btn-secondary" :disabled="busy">Deny</button>
                    </div>
                </form>
            </template>
            <p v-else-if="!error" class="text-slate-500">Loading&hellip;</p>
        </div>
    </div>
</template>
<script>
    import axios from 'axios'

    export default {
        data(){
            return {
                details: null,
                error: '',
                busy: false,
                days: 7,
                form: { scopes: [], per_order_cap_inr: 500, total_cap_inr: 1000 }
            }
        },
        async created(){
            try {
                const response = await axios.get(`me/oauth/requests/${encodeURIComponent(this.$route.query.request || '')}`)
                this.details = response.data
                this.form.scopes = [...response.data.requested_scopes]
            } catch (e) {
                this.error = this.message(e)
            }
        },
        methods: {
            message(e){
                const api = e.response && e.response.data && e.response.data.error
                return api ? api.message : 'Could not reach the store.'
            },
            async decide(approve){
                if(approve && !this.form.scopes.length){ this.error = 'Choose at least one thing it may do.'; return }
                if(approve && this.form.per_order_cap_inr > this.form.total_cap_inr){ this.error = 'The per-order limit cannot be more than the total limit.'; return }
                this.busy = true
                try {
                    const response = await axios.post(`me/oauth/requests/${this.details.id}/decision`,
                        { approve, ...this.form, expires_in_hours: this.days * 24 })
                    // Back to the AI app, with the code (or the refusal).
                    window.location.assign(response.data.redirect_to)
                } catch (e) {
                    this.error = this.message(e)
                    this.busy = false
                }
            }
        }
    }
</script>
