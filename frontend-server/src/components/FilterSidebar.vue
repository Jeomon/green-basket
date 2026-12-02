<template>
    <aside class="card-pad space-y-6 lg:sticky lg:top-20 lg:self-start">
        <h2 class="text-sm font-bold uppercase tracking-wide text-slate-500">Filters</h2>
        <fieldset v-for="group in groups" :key="group.key">
            <legend class="mb-2 text-sm font-semibold text-slate-800">{{ group.title }}</legend>
            <div v-if="group.values.length" class="space-y-2">
                <label v-for="value in group.values" :key="value" class="flex cursor-pointer items-center gap-2 text-sm text-slate-600">
                    <input v-model="queryParams[group.key]" type="checkbox" :value="value" class="h-4 w-4 rounded border-slate-300 text-green-600 focus:ring-green-600">
                    {{ value }}
                </label>
            </div>
            <p v-else class="text-sm text-slate-400">Not available</p>
        </fieldset>
    </aside>
</template>
<script>
    export default {
        props: {
            suppliers: { type: Set, required: true },
            origins: { type: Set, required: true },
            // {suppliers: [], origins: []}; the checkboxes edit these arrays in place
            queryParams: { type: Object, required: true }
        },
        computed: {
            groups(){
                return [
                    { key: 'suppliers', title: 'Supplier', values: [...this.suppliers] },
                    { key: 'origins', title: 'Origin', values: [...this.origins] }
                ]
            }
        }
    }
</script>
