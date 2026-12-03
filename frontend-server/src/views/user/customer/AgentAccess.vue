<template>
    <div class="space-y-6">
        <div class="card-pad">
            <h1 class="page-title">AI agents</h1>
            <p class="page-sub">Let an AI agent shop for you with a budget you set. You can take its access away at any time.</p>
        </div>

        <p v-if="error" class="rounded-xl bg-red-50 px-4 py-3 text-sm font-medium text-red-700 ring-1 ring-inset ring-red-200" role="alert">{{ error }}</p>
        <p v-if="notice" class="rounded-xl bg-amber-50 px-4 py-3 text-sm font-medium text-amber-800 ring-1 ring-inset ring-amber-200" role="alert">{{ notice }}</p>

        <!-- wallet -->
        <section class="card-pad flex flex-wrap items-center gap-4">
            <div>
                <p class="text-xs font-semibold uppercase tracking-wide text-slate-500">Wallet balance</p>
                <p class="text-3xl font-extrabold text-slate-800">{{ money(wallet.balance_inr) }}</p>
            </div>
            <form @submit.prevent="topUp" class="ml-auto flex items-center gap-2">
                <label class="sr-only" for="topup">Top-up amount in rupees</label>
                <div class="input-group w-64">
                    <span class="flex items-center pl-3.5 text-slate-500">₹</span>
                    <input id="topup" v-model.number="topUpAmount" type="number" min="1" step="1" class="!pl-1.5">
                    <button class="btn-primary">Add money</button>
                </div>
            </form>
        </section>

        <!-- waiting for the person -->
        <section>
            <h2 class="mb-3 text-lg font-bold text-slate-800">Waiting for your approval <span v-if="pending.length" class="badge-amber ml-1 align-middle">{{ pending.length }}</span></h2>
            <div v-if="!pending.length" class="card-pad text-slate-500">Nothing is waiting. An agent that tries to spend past its limits will show up here.</div>
            <div v-for="approval in pending" :key="approval.id" :id="'approval-'+approval.id" :class="['card-pad mb-3 border-l-4 border-amber-500', approval.id===focusApproval ? 'ring-2 ring-amber-400' : '']">
                <p class="font-semibold text-slate-800">{{ approval.agent }} wants to spend <span class="text-green-700">{{ money(approval.amount_inr) }}</span></p>
                <p class="mt-0.5 text-sm text-slate-500">{{ reasonText(approval.reason) }}</p>
                <ul class="mt-3 divide-y divide-slate-200 rounded-xl bg-slate-50 px-4 text-sm text-slate-700">
                    <li v-for="item in approval.items" :key="item.product_id" class="flex justify-between py-2"><span>{{ item.quantity }} &times; {{ item.name }} <span class="text-slate-400">({{ item.unit }})</span></span><span class="font-medium">{{ money(item.line_total_inr) }}</span></li>
                </ul>
                <div class="mt-4 flex gap-2">
                    <button @click="decide(approval,'approve')" class="btn-primary">Approve and pay</button>
                    <button @click="decide(approval,'reject')" class="btn-secondary">Reject</button>
                </div>
            </div>
        </section>

        <!-- access given -->
        <section>
            <div class="mb-3 flex items-center">
                <h2 class="text-lg font-bold text-slate-800">Agent access</h2>
                <button @click="showForm=!showForm" :class="[showForm ? 'btn-secondary' : 'btn-primary', 'ml-auto']">{{ showForm ? 'Cancel' : 'Give an agent access' }}</button>
            </div>

            <form v-if="showForm" @submit.prevent="createDelegation" class="card-pad mb-4 grid gap-4 sm:grid-cols-2">
                <div>
                    <label class="field-label" for="agent-name">Agent name</label>
                    <input id="agent-name" v-model="form.agent_name" required maxlength="60" class="field" placeholder="GroceryBot">
                </div>
                <div>
                    <label class="field-label" for="agent-hours">Expires after (hours)</label>
                    <input id="agent-hours" v-model.number="form.expires_in_hours" type="number" min="1" max="720" required class="field">
                </div>
                <div>
                    <label class="field-label" for="agent-order">Most it may spend in one order (&#8377;)</label>
                    <input id="agent-order" v-model.number="form.per_order_cap_inr" type="number" min="1" required class="field">
                </div>
                <div>
                    <label class="field-label" for="agent-total">Most it may spend in total (&#8377;)</label>
                    <input id="agent-total" v-model.number="form.total_cap_inr" type="number" min="1" required class="field">
                </div>
                <fieldset class="sm:col-span-2">
                    <legend class="field-label">What it may do</legend>
                    <label v-for="scope in scopes" :key="scope.name" class="flex cursor-pointer items-center gap-2 py-1 text-sm text-slate-700">
                        <input type="checkbox" :value="scope.name" v-model="form.scopes" class="h-4 w-4 rounded border-slate-300 text-green-600 focus:ring-green-600">
                        {{ scope.description }} <code class="rounded bg-slate-100 px-1.5 py-0.5 text-xs text-slate-500">{{ scope.name }}</code>
                    </label>
                </fieldset>
                <div class="sm:col-span-2"><button class="btn-primary">Create access</button></div>
            </form>

            <div v-if="created" class="card-pad mb-4 border-l-4 border-green-600 bg-green-50">
                <p class="font-semibold text-slate-800">Access created for {{ created.agent_name }}. Copy the token now: it is shown only once.</p>
                <p class="mt-3 text-xs font-semibold uppercase tracking-wide text-slate-500">Token</p>
                <code class="mt-1 block select-all break-all rounded-xl bg-white px-3 py-2 text-sm ring-1 ring-inset ring-slate-300">{{ created.token }}</code>
                <p class="mt-3 text-sm text-slate-600">Give the agent this token with the store's MCP address. An AI app such as Claude adds it as a custom connector.</p>
                <code class="mt-1 block select-all break-all rounded-xl bg-white px-3 py-2 text-sm ring-1 ring-inset ring-slate-300">{{ mcpUrl }}</code>
                <button @click="created=null" class="btn-secondary mt-4">I have copied it</button>
            </div>

            <div v-if="!delegations.length" class="card-pad text-slate-500">No agent has access yet.</div>
            <div v-for="d in delegations" :key="d.id" class="card-pad mb-3">
                <div class="flex flex-wrap items-center gap-2">
                    <p class="text-lg font-semibold text-slate-800">{{ d.agent_name }}</p>
                    <span :class="badge(d.status)">{{ d.status }}</span>
                    <button v-if="d.status==='active'" @click="revoke(d)" class="btn-danger btn-sm ml-auto">Revoke access</button>
                </div>
                <p class="mt-1 text-sm text-slate-600">
                    Spent {{ money(d.spent_inr) }} of {{ money(d.total_cap_inr) }} &middot; up to {{ money(d.per_order_cap_inr) }} per order
                    &middot; expires {{ when(d.expires_at) }}<span v-if="d.last_used_at"> &middot; last used {{ when(d.last_used_at) }}</span>
                </p>
                <div class="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-200" role="progressbar" :aria-valuenow="d.spent_inr" aria-valuemin="0" :aria-valuemax="d.total_cap_inr">
                    <div :class="['h-2 rounded-full', d.spent_inr>d.total_cap_inr ? 'bg-amber-500' : 'bg-green-600']" :style="{width: spentPercent(d)+'%'}"></div>
                </div>
                <p class="mt-3 flex flex-wrap gap-1.5"><code v-for="scope in d.scopes" :key="scope" class="rounded-md bg-slate-100 px-1.5 py-0.5 text-xs text-slate-600">{{ scope }}</code></p>
                <p v-if="mandateFor(d)" class="mt-2 text-xs text-slate-500">Signed consent <code>{{ mandateFor(d).mandate_id }}</code> &middot; receipts this agent gets cite it</p>
            </div>
        </section>

        <!-- browser agent (WebMCP) -->
        <section id="browser-agent">
            <h2 class="mb-1 text-lg font-bold text-slate-800">Agent in this browser <span class="badge-slate ml-1 align-middle">WebMCP</span></h2>
            <p class="mb-3 text-sm text-slate-500">Lets the AI assistant built into your browser shop on this page, with its own limits. The basket on screen updates as it works.</p>
            <div class="card-pad">
                <template v-if="!browserAgent.supported">
                    <p class="text-sm text-slate-600">This browser does not offer WebMCP yet. It is in Chrome 149 (origin trial, or <code>chrome://flags/#enable-webmcp-testing</code>) and Edge 150.</p>
                </template>
                <template v-else-if="browserAgent.on">
                    <p class="font-semibold text-slate-800"><span class="badge-green mr-1">on</span> {{ browserAgent.tools.length }} tools offered to your browser's agent</p>
                    <p class="mt-1 flex flex-wrap gap-1.5"><code v-for="tool in browserAgent.tools" :key="tool" class="rounded-md bg-slate-100 px-1.5 py-0.5 text-xs text-slate-600">{{ tool }}</code></p>
                    <p class="mt-2 text-sm text-slate-500">It spends only within its limits, shown above in "Agent access" (look for "{{ browserAgentName }}"); more than that waits for your approval here.</p>
                    <button @click="browserAgentOff" class="btn-secondary mt-3">Turn off</button>
                </template>
                <form v-else @submit.prevent="browserAgentOn" class="grid gap-3 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
                    <div>
                        <label class="field-label" for="ba-order">Most it may spend in one order (&#8377;)</label>
                        <input id="ba-order" v-model.number="browserAgentForm.per_order_cap_inr" type="number" min="1" required class="field">
                    </div>
                    <div>
                        <label class="field-label" for="ba-total">Most it may spend in total (&#8377;)</label>
                        <input id="ba-total" v-model.number="browserAgentForm.total_cap_inr" type="number" min="1" required class="field">
                    </div>
                    <button class="btn-primary">Turn on</button>
                </form>
            </div>
        </section>

        <!-- memory -->
        <section>
            <h2 class="mb-1 text-lg font-bold text-slate-800">What agents remember about you</h2>
            <p class="mb-3 text-sm text-slate-500">Agents with the memory scopes read and write these to shop the way you like. Every entry shows who wrote it.</p>
            <form @submit.prevent="saveMemory" class="card-pad mb-3 grid gap-3 sm:grid-cols-[12rem_1fr_auto] sm:items-end">
                <div>
                    <label class="field-label" for="mem-key">Name</label>
                    <input id="mem-key" v-model.trim="memoryForm.key" required maxlength="40" pattern="[a-z0-9][a-z0-9_.\-]*" class="field" placeholder="diet">
                </div>
                <div>
                    <label class="field-label" for="mem-value">Value</label>
                    <input id="mem-value" v-model.trim="memoryForm.value" required maxlength="500" class="field" placeholder="vegetarian, no mushrooms">
                </div>
                <button class="btn-primary">Save</button>
            </form>
            <div v-if="!memory.length" class="card-pad text-slate-500">Nothing saved yet.</div>
            <div v-else class="card overflow-x-auto">
                <table class="table-clean">
                    <thead><tr><th>Name</th><th>Value</th><th>Written by</th><th>Updated</th><th></th></tr></thead>
                    <tbody>
                        <tr v-for="entry in memory" :key="entry.key">
                            <td><code class="text-xs">{{ entry.key }}</code></td>
                            <td>{{ entry.value }}</td>
                            <td>{{ entry.written_by==='user' ? 'You' : entry.written_by }}</td>
                            <td class="whitespace-nowrap text-slate-500">{{ when(entry.updated_at) }}</td>
                            <td><button @click="forget(entry)" class="btn-secondary btn-sm">Delete</button></td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>

        <!-- activity -->
        <section>
            <h2 class="mb-3 text-lg font-bold text-slate-800">Activity</h2>
            <div v-if="!events.length" class="card-pad text-slate-500">No activity yet.</div>
            <div v-else class="card overflow-x-auto">
                <table class="table-clean">
                    <thead><tr><th>Time</th><th>Who</th><th>Action</th><th>Result</th><th>Amount</th></tr></thead>
                    <tbody>
                        <tr v-for="event in events" :key="event.id">
                            <td class="whitespace-nowrap text-slate-500">{{ when(event.time) }}</td>
                            <td>{{ event.actor==='agent' ? event.agent : 'You' }}</td>
                            <td><code class="text-xs">{{ event.action }}</code></td>
                            <td><span :class="outcomeClass(event.outcome)">{{ event.outcome.replace('_',' ') }}</span></td>
                            <td>{{ event.amount_inr!==null ? money(event.amount_inr) : '' }}</td>
                        </tr>
                    </tbody>
                </table>
            </div>
        </section>
    </div>
</template>
<script>
    import axios from 'axios'
    import moment from 'moment'
    import * as webmcp from '../../../webmcp'

    let razorpayScript = null
    function loadRazorpay(){
        if(window.Razorpay){ return Promise.resolve() }
        razorpayScript = razorpayScript || new Promise((resolve, reject)=>{
            const tag = document.createElement('script')
            tag.src = 'https://checkout.razorpay.com/v1/checkout.js'
            tag.onload = resolve
            tag.onerror = ()=>{ razorpayScript = null; reject() }
            document.head.appendChild(tag)
        })
        return razorpayScript
    }

    export default {
        data(){
            return {
                wallet: { balance_inr: 0 },
                scopes: [],
                delegations: [],
                approvals: [],
                events: [],
                memory: [],
                mandates: [],
                memoryForm: { key: '', value: '' },
                // Set when the person arrives from an agent's approval link (?approval=<id>).
                focusApproval: this.$route.query.approval || null,
                topUpAmount: 500,
                showForm: false,
                created: null,
                error: '',
                notice: '',
                browserAgentName: 'Browser agent (this tab)',
                browserAgent: { supported: webmcp.supported(), on: !!webmcp.session(), tools: webmcp.TOOL_NAMES },
                browserAgentForm: { per_order_cap_inr: 300, total_cap_inr: 1000 },
                timer: null,
                mcpUrl: '',
                form: {
                    agent_name: '',
                    expires_in_hours: 24,
                    per_order_cap_inr: 500,
                    total_cap_inr: 1000,
                    scopes: ['catalog:read','cart:read','cart:write','order:place']
                }
            }
        },
        computed: {
            pending(){
                return this.approvals.filter(a=>a.status==='pending')
            }
        },
        async created(){
            await this.refresh()
            if(this.focusApproval){
                this.$nextTick(()=>{
                    const card = document.getElementById('approval-'+this.focusApproval)
                    if(card){ card.scrollIntoView({behavior:'smooth', block:'center'}) }
                    // Its own field: call() clears `error` on every successful request, including the 4 s refresh.
                    else { this.notice = 'That request is no longer waiting: it was already decided, or the agent lost access.' }
                })
            }
            const scopes = await this.call(()=>axios.get('me/scopes'))
            if(scopes){ this.scopes = scopes.scopes; this.mcpUrl = scopes.mcp_url }
            // An agent can ask for approval at any moment, so keep the page current.
            this.timer = setInterval(()=>this.refresh(), 4000)
        },
        beforeUnmount(){
            clearInterval(this.timer)
        },
        methods: {
            // The API answers errors with {error: {message}}; show that instead of a stack trace.
            async call(request){
                try {
                    const response = await request()
                    this.error = ''
                    return response.data
                } catch (e) {
                    const api = e.response && e.response.data && e.response.data.error
                    this.error = api ? api.message : 'Could not reach the store.'
                    return null
                }
            },
            async refresh(){
                const [wallet, delegations, approvals, audit, memory, mandates] = await Promise.all([
                    this.call(()=>axios.get('me/wallet')),
                    this.call(()=>axios.get('me/delegations')),
                    this.call(()=>axios.get('me/approvals')),
                    this.call(()=>axios.get('me/audit',{params:{limit:40}})),
                    this.call(()=>axios.get('me/memory')),
                    this.call(()=>axios.get('me/mandates'))
                ])
                if(wallet){ this.wallet = wallet }
                if(delegations){ this.delegations = delegations.delegations }
                const tabAgent = webmcp.session()
                if(delegations && tabAgent && !this.delegations.some(d => d.id === tabAgent.delegation_id && d.status === 'active')){
                    await webmcp.disable()
                }
                this.browserAgent.on = !!webmcp.session()
                if(approvals){ this.approvals = approvals.approvals }
                if(audit){ this.events = audit.events }
                if(memory){ this.memory = memory.entries }
                if(mandates){ this.mandates = mandates.mandates.map(m=>m.mandate) }
            },
            async topUp(){
                const started = await this.call(()=>axios.post('me/wallet/topup',{amount_inr:this.topUpAmount}))
                if(!started){ return }
                if(started.provider !== 'razorpay'){ this.refresh(); return }
                // Razorpay Checkout collects the payment; the store credits the wallet only after
                // verifying Razorpay's signature (or its webhook), never on the page's word.
                try { await loadRazorpay() } catch (e) { this.error = 'Could not load Razorpay Checkout.'; return }
                const checkout = new window.Razorpay({
                    key: started.key_id, order_id: started.order_id, amount: started.amount_paise,
                    currency: started.currency, name: 'Green Basket', description: 'Wallet top-up',
                    theme: { color: '#15803d' },
                    handler: async (proof)=>{
                        if(await this.call(()=>axios.post('me/wallet/topup/confirm', proof))){ this.refresh() }
                    }
                })
                checkout.on('payment.failed', (response)=>{ this.error = 'Payment failed: ' + response.error.description })
                checkout.open()
            },
            async createDelegation(){
                if(!this.form.scopes.length){ this.error = 'Choose at least one thing the agent may do.'; return }
                if(this.form.per_order_cap_inr > this.form.total_cap_inr){ this.error = 'The per-order limit cannot be more than the total limit.'; return }
                const created = await this.call(()=>axios.post('me/delegations',this.form))
                if(created){
                    this.created = created
                    this.showForm = false
                    this.form.agent_name = ''
                    this.refresh()
                }
            },
            async revoke(d){
                if(!window.confirm(`Take away ${d.agent_name}'s access? It stops working at once.`)){ return }
                if(await this.call(()=>axios.post(`me/delegations/${d.id}/revoke`))){ this.refresh() }
            },
            async decide(approval, action){
                if(await this.call(()=>axios.post(`me/approvals/${approval.id}/${action}`))){ this.refresh() }
                else { this.refresh() }
            },
            async browserAgentOn(){
                if(this.browserAgentForm.per_order_cap_inr > this.browserAgentForm.total_cap_inr){ this.error = 'The per-order limit cannot be more than the total limit.'; return }
                try {
                    await webmcp.enable(this.browserAgentForm)
                    this.error = ''
                } catch (e) {
                    const api = e.response && e.response.data && e.response.data.error
                    this.error = api ? api.message : 'Could not turn on the browser agent.'
                }
                this.browserAgent.on = !!webmcp.session()
                this.refresh()
            },
            async browserAgentOff(){
                await webmcp.disable()
                this.browserAgent.on = false
                this.refresh()
            },
            async saveMemory(){
                const { key, value } = this.memoryForm
                if(await this.call(()=>axios.put(`me/memory/${encodeURIComponent(key)}`,{value}))){
                    this.memoryForm = { key: '', value: '' }
                    this.refresh()
                }
            },
            async forget(entry){
                if(await this.call(()=>axios.delete(`me/memory/${encodeURIComponent(entry.key)}`))){ this.refresh() }
            },
            mandateFor(d){
                return this.mandates.find(m=>m.type==='intent_mandate' && m.delegation_id===d.id)
            },
            money(value){
                return '\u20B9' + Number(value || 0).toFixed(2)
            },
            when(iso){
                return moment.utc(iso).local().format('DD/MM/YYYY HH:mm')
            },
            spentPercent(d){
                return Math.min(100, Math.round(100 * d.spent_inr / d.total_cap_inr))
            },
            reasonText(reason){
                return reason==='over_per_order_cap'
                    ? 'This order is more than the most you let it spend at once.'
                    : 'This would take it past the total you let it spend.'
            },
            badge(status){
                return status==='active' ? 'badge-green' : 'badge-slate'
            },
            outcomeClass(outcome){
                return {
                    ok: 'badge-green',
                    denied: 'badge-red',
                    error: 'badge-red',
                    approval_required: 'badge-amber'
                }[outcome]
            }
        }
    }
</script>
