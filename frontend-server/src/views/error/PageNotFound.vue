<template>
    <div class="mx-auto flex min-h-[calc(100vh-4rem)] max-w-md flex-col items-center justify-center px-6 text-center">
        <img class="w-64" src="../../assets/404.svg" alt="">
        <h1 class="mt-6 text-2xl font-bold text-slate-800">We cannot find that page</h1>
        <p class="mt-2 text-slate-500">The link may be old, or the page may have moved.</p>
        <RouterLink :to="{name: 'home'}" class="btn-primary mt-6">Back to the store</RouterLink>
    </div>
</template>
