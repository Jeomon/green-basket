<template>
    <div v-if="product" class="page">
        <nav class="mb-5 text-sm text-slate-500" aria-label="Breadcrumb">
            <RouterLink class="hover:text-green-700" :to="{name: 'home'}">Home</RouterLink>
            <span class="mx-1.5">/</span>
            <RouterLink class="hover:text-green-700" :to="{name: 'category_search', query: {content: product.category}}">{{ product.category }}</RouterLink>
            <span class="mx-1.5">/</span>
            <span class="font-medium text-slate-700">{{ product.name }}</span>
        </nav>

        <div class="card grid gap-8 overflow-hidden p-5 md:grid-cols-2 md:p-8">
            <div class="overflow-hidden rounded-2xl bg-slate-200">
                <img :class="['aspect-square w-full object-cover', {'grayscale opacity-70': !product.inventory}]" :src="$api+'product/static/'+product.product_image" :alt="product.name">
            </div>
            <div class="flex flex-col">
                <div class="flex flex-wrap items-center gap-2">
                    <span v-if="product.inventory" class="badge-green">In stock</span>
                    <span v-else class="badge-red">Out of stock</span>
                    <span v-if="product.inventory&&product.discount" class="badge-amber">{{ product.discount }}% off</span>
                </div>
                <h1 class="mt-3 text-3xl font-bold text-slate-800 sm:text-4xl">{{ product.name }}</h1>
                <p class="mt-2 flex items-center gap-1 text-sm text-slate-600"><svg class="h-4 w-4 text-amber-400" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10.868 2.884c-.321-.772-1.415-.772-1.736 0l-1.83 4.401-4.753.381c-.833.067-1.171 1.107-.536 1.651l3.62 3.102-1.106 4.637c-.194.813.691 1.456 1.405 1.02L10 15.591l4.069 2.485c.713.436 1.598-.207 1.404-1.02l-1.106-4.637 3.62-3.102c.635-.544.297-1.584-.536-1.65l-4.752-.382-1.831-4.401z" clip-rule="evenodd" /></svg><span class="font-semibold">{{ product.rating }}</span>/5 &middot; {{ reviews ? reviews.length : 0 }} ratings</p>

                <div class="mt-6">
                    <template v-if="product.inventory">
                        <p class="flex items-baseline gap-3">
                            <span class="text-4xl font-extrabold text-green-700">₹{{ (product.price*(form.quantity?form.quantity:1)*(1-(product.discount/100))).toFixed(2) }}</span>
                            <span v-if="product.discount" class="text-lg text-slate-400 line-through">₹{{ (product.price*(form.quantity?form.quantity:1)).toFixed(2) }}</span>
                        </p>
                        <p v-if="product.discount" class="mt-1 text-sm font-medium text-green-700">You save {{ product.discount }}%</p>
                    </template>
                    <p v-else class="text-2xl font-bold text-slate-400">Currently unavailable</p>
                    <p class="mt-1 text-xs text-slate-500">Inclusive of all taxes &middot; sold per {{ product.unit }}</p>
                </div>

                <form v-if="product.inventory" @submit.prevent="submitOrder" class="mt-6 flex flex-wrap items-end gap-3">
                    <div class="w-44">
                        <label for="qty" class="field-label">Quantity</label>
                        <select v-model="form.quantity" id="qty" class="field cursor-pointer" name="qty">
                            <option :value="null" disabled>Pick a quantity</option>
                            <option v-for="qty in quantity_available" :key="qty" :value="qty">{{ qty }} {{ product.unit }}</option>
                        </select>
                    </div>
                    <button class="btn-primary px-6 py-3 text-base" type="submit"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.6" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M2.25 3h1.386c.51 0 .955.343 1.087.835l.383 1.437M7.5 14.25a3 3 0 00-3 3h15.75m-12.75-3h11.218c1.121-2.3 2.1-4.684 2.924-7.138a60.114 60.114 0 00-16.536-1.84M7.5 14.25L5.106 5.272M6 20.25a.75.75 0 11-1.5 0 .75.75 0 011.5 0zm12.75 0a.75.75 0 11-1.5 0 .75.75 0 011.5 0z" /></svg>Add to basket</button>
                </form>
                <button v-else disabled class="btn-secondary mt-6 w-fit px-6 py-3" type="button">Out of stock</button>

                <dl class="mt-8 grid grid-cols-2 gap-4 border-t border-slate-200 pt-6 text-sm">
                    <div><dt class="text-slate-500">Supplier</dt><dd class="font-medium text-slate-800">{{ product.supplier }}</dd></div>
                    <div><dt class="text-slate-500">Origin</dt><dd class="font-medium text-slate-800">{{ product.origin }}</dd></div>
                    <div class="col-span-2"><dt class="text-slate-500">Product ID</dt><dd class="break-all font-mono text-xs text-slate-600">{{ product.id }}</dd></div>
                </dl>
            </div>
        </div>

        <section class="card-pad mt-6">
            <h2 class="text-xl font-bold text-slate-800">About this product</h2>
            <p class="mt-2 max-w-3xl text-slate-600">{{ product.description }}</p>
        </section>

        <div class="mt-6 grid gap-6 lg:grid-cols-2">
            <section class="card-pad">
                <h2 class="text-xl font-bold text-slate-800">Ratings</h2>
                <p class="mt-2 flex items-center gap-2 text-3xl font-extrabold text-slate-800"><svg class="h-6 w-6 text-amber-400" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10.868 2.884c-.321-.772-1.415-.772-1.736 0l-1.83 4.401-4.753.381c-.833.067-1.171 1.107-.536 1.651l3.62 3.102-1.106 4.637c-.194.813.691 1.456 1.405 1.02L10 15.591l4.069 2.485c.713.436 1.598-.207 1.404-1.02l-1.106-4.637 3.62-3.102c.635-.544.297-1.584-.536-1.65l-4.752-.382-1.831-4.401z" clip-rule="evenodd" /></svg>{{ product.rating }}<span class="text-base font-medium text-slate-500">/ 5</span></p>
                <p class="text-sm text-slate-500">{{ reviews ? reviews.length : 0 }} ratings</p>
                <div class="mt-4 space-y-2">
                    <div v-for="[star,rating] of Object.entries(product.ratings)" :key="star" class="flex items-center gap-3 text-sm">
                        <span class="w-4 font-medium text-slate-600">{{ star }}</span>
                        <div class="h-2 flex-1 overflow-hidden rounded-full bg-slate-200">
                            <div :style="{width: `${reviews&&reviews.length?(rating/reviews.length)*100:0}%`}" class="h-full rounded-full bg-amber-400"></div>
                        </div>
                        <span class="w-6 text-right text-slate-500">{{ rating }}</span>
                    </div>
                </div>
            </section>

            <form @submit.prevent="submitReview" class="card-pad">
                <h2 class="text-xl font-bold text-slate-800">Write a review <span class="text-sm font-normal text-slate-500">(sign in required)</span></h2>
                <label class="field-label mt-4" for="review-title">Title</label>
                <input v-model="review.title" id="review-title" type="text" class="field" placeholder="Give your review a title"/>
                <p v-if="v$.review.title.$error" class="field-error">{{ v$.review.title.$errors[0].$message }}</p>
                <label class="field-label mt-3" for="review-content">Review</label>
                <textarea v-model="review.content" id="review-content" class="field resize-none" placeholder="We are eager to hear from you" rows="4"></textarea>
                <p v-if="v$.review.content.$error" class="field-error">{{ v$.review.content.$errors[0].$message }}</p>
                <div class="mt-3 flex items-center gap-2">
                    <span class="text-sm font-medium text-slate-600">Your rating</span>
                    <div @mouseleave="resetRating" ref="ratingSection" class="flex items-center">
                        <div v-for="star in 5" :key="star">
                            <input v-model="review.rating" @change="ratingChange(star)" class="hidden" type="radio" :id="star" :value="star" required>
                            <label @mouseover="starHover(star)" class="cursor-pointer" :for="star">
                                <svg :rel="star" class="h-8 w-8 text-slate-200" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10.868 2.884c-.321-.772-1.415-.772-1.736 0l-1.83 4.401-4.753.381c-.833.067-1.171 1.107-.536 1.651l3.62 3.102-1.106 4.637c-.194.813.691 1.456 1.405 1.02L10 15.591l4.069 2.485c.713.436 1.598-.207 1.404-1.02l-1.106-4.637 3.62-3.102c.635-.544.297-1.584-.536-1.65l-4.752-.382-1.831-4.401z" clip-rule="evenodd" /></svg>
                            </label>
                        </div>
                    </div>
                </div>
                <button type="submit" class="btn-primary mt-4">Post review</button>
            </form>
        </div>

        <section class="mt-6">
            <h2 class="mb-4 text-xl font-bold text-slate-800">Reviews</h2>
            <div v-if="reviews&&reviews.length" class="space-y-4">
                <article v-for="review in reviews" :key="review.user_id" class="card-pad">
                    <div class="flex items-center gap-3">
                        <img class="h-11 w-11 rounded-full object-cover" :src="$api+'user/static/'+review.image" alt="">
                        <div class="min-w-0 flex-1">
                            <h3 class="font-semibold text-slate-800">{{ review.name }}</h3>
                            <p class="text-xs text-slate-500">Posted {{ dateFromNow(review.posted_on) }}</p>
                        </div>
                        <div class="flex"><svg v-for="n in review.rating" :key="n" class="h-5 w-5 text-amber-400" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10.868 2.884c-.321-.772-1.415-.772-1.736 0l-1.83 4.401-4.753.381c-.833.067-1.171 1.107-.536 1.651l3.62 3.102-1.106 4.637c-.194.813.691 1.456 1.405 1.02L10 15.591l4.069 2.485c.713.436 1.598-.207 1.404-1.02l-1.106-4.637 3.62-3.102c.635-.544.297-1.584-.536-1.65l-4.752-.382-1.831-4.401z" clip-rule="evenodd" /></svg></div>
                        <button v-if="user&&user.id==review.user_id" type="button" @click="onDelete" class="rounded-lg p-2 text-red-500 hover:bg-red-50" aria-label="Delete your review"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="1.5" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" d="M14.74 9l-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 01-2.244 2.077H8.084a2.25 2.25 0 01-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 00-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 013.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 00-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 00-7.5 0" /></svg></button>
                    </div>
                    <h4 class="mt-3 font-semibold text-slate-800">{{ review.title }}</h4>
                    <p class="mt-1 text-slate-600">{{ review.content }}</p>
                    <div class="mt-3 flex items-center gap-4 text-slate-400">
                        <button type="button" @click="sentiment(review.user_id,product.id,'like',review.likes,review.dislikes)" class="flex items-center gap-1.5 hover:text-green-700" aria-label="Like"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M7.493 18.75c-.425 0-.82-.236-.975-.632A7.48 7.48 0 016 15.375c0-1.75.599-3.358 1.602-4.634.151-.192.373-.309.6-.397.473-.183.89-.514 1.212-.924a9.042 9.042 0 012.861-2.4c.723-.384 1.35-.956 1.653-1.715a4.498 4.498 0 00.322-1.672V3a.75.75 0 01.75-.75 2.25 2.25 0 012.25 2.25c0 1.152-.26 2.243-.723 3.218-.266.558.107 1.282.725 1.282h3.126c1.026 0 1.945.694 2.054 1.715.045.422.068.85.068 1.285a11.95 11.95 0 01-2.649 7.521c-.388.482-.987.729-1.605.729H14.23c-.483 0-.964-.078-1.423-.23l-3.114-1.04a4.501 4.501 0 00-1.423-.23h-.777zM2.331 10.977a11.969 11.969 0 00-.831 4.398 12 12 0 00.52 3.507c.26.85 1.084 1.368 1.973 1.368H4.9c.445 0 .72-.498.523-.898a8.963 8.963 0 01-.924-3.977c0-1.708.476-3.305 1.302-4.666.245-.403-.028-.959-.5-.959H4.25c-.832 0-1.612.453-1.918 1.227z" /></svg><span class="text-sm font-medium text-slate-500">{{ review.likes }}</span></button>
                        <button type="button" @click="sentiment(review.user_id,product.id,'dislike',review.likes,review.dislikes)" class="flex items-center gap-1.5 hover:text-red-600" aria-label="Dislike"><svg class="h-5 w-5" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor"><path d="M15.73 5.25h1.035A7.465 7.465 0 0118 9.375a7.465 7.465 0 01-1.235 4.125h-.148c-.806 0-1.534.446-2.031 1.08a9.04 9.04 0 01-2.861 2.4c-.723.384-1.35.956-1.653 1.715a4.498 4.498 0 00-.322 1.672V21a.75.75 0 01-.75.75 2.25 2.25 0 01-2.25-2.25c0-1.152.26-2.243.723-3.218C7.74 15.724 7.366 15 6.748 15H3.622c-1.026 0-1.945-.694-2.054-1.715A12.134 12.134 0 011.5 12c0-2.848.992-5.464 2.649-7.521.388-.482.987-.729 1.605-.729H9.77a4.5 4.5 0 011.423.23l3.114 1.04a4.5 4.5 0 001.423.23zM21.669 13.773c.536-1.362.831-2.845.831-4.398 0-1.22-.182-2.398-.52-3.507-.26-.85-1.084-1.368-1.973-1.368H19.1c-.445 0-.72.498-.523.898.591 1.2.924 2.55.924 3.977a8.959 8.959 0 01-1.302 4.666c-.245.403.028.959.5.959h1.053c.832 0 1.612-.453 1.918-1.227z" /></svg><span class="text-sm font-medium text-slate-500">{{ review.dislikes }}</span></button>
                    </div>
                </article>
            </div>
            <div v-else class="card-pad py-12 text-center text-slate-500">No reviews yet. Be the first to write one.</div>
        </section>
    </div>
</template>
<script>
    import auth from '@/auth'
    import { mapGetters } from 'vuex'
    import { helpers,required } from '@vuelidate/validators'
    import useVuelidate from '@vuelidate/core'
    import moment from 'moment'

    export default {
        data(){
            return {
                form: {
                    id: this.$route.params.id,
                    quantity: null,
               },
               v$: useVuelidate(),
               review: {
                    id: this.$route.params.id,
                    title: null,
                    content: null,
                    rating: null,
               },
               ratingChecked:false,
               ratingValue:0,
               like:false,
               dislike:false,
               likeCount:0,
               dislikeCount:0,
               review_user_id:null,
               review_user_status:[]
            }
        },
        validations: {
            review: {
                title: {
                    required :helpers.withMessage("This field is required",required)
                },
                content: {
                    required :helpers.withMessage("This field is required",required)
                },
                rating: {
                    required :helpers.withMessage("This field is required",required)
                },
            }
        },
        computed: {
            ...mapGetters(['product','reviews','user']),
            quantity_available(){
                if(this.product.inventory<5){
                    return this.product.inventory
                }
                else{
                    return 5
                }
            }
        },
        created(){
            let id=this.$route.params.id
            this.$store.dispatch('get_product',id)
            if(auth.isAuthenticated()&&!this.user){
                this.$store.dispatch('get_user')
            }
        },
        watch: {
            '$route.params.id':function(id){
                this.$store.dispatch('get_product',id)
            }
        },
        methods: {
            dateFromNow(date){
                let dateString=new Date(date).toISOString()
                return moment(dateString,'YYYY-MM-DD HH:mm:ss').fromNow(false)
            },
            sentiment(user_id,product_id,sentiment,likes,dislikes){
                if(this.review_user_id!=user_id){
                    this.review_user_id=user_id
                    this.likeCount=likes
                    this.dislikeCount=dislikes
                    this.like=false
                    this.dislike=false
                }
                if(this.review_user_id==user_id){
                    switch(sentiment){
                        case 'like':{
                            if(this.like==false&&this.dislike==false){
                                this.like=true
                                this.likeCount+=1
                                console.log('Like',this.likeCount,'Dislike',this.dislikeCount);
                            }
                            else if(this.like==false&&this.dislike==true){
                                this.likeCount+=1
                                this.dislikeCount-=1
                                this.like=true
                                this.dislike=false
                                console.log('Like',this.likeCount,'Dislike',this.dislikeCount);
                            }
                            else{
                                console.log('Like',this.likeCount,'Dislike',this.dislikeCount);
                            }
                            break
                        }
                        case 'dislike':{
                            if(this.dislike==false&&this.like==false){
                                this.dislike=true
                                this.dislikeCount+=1
                                console.log('Like',this.likeCount,'Dislike',this.dislikeCount);
                            }
                            else if(this.dislike==false&&this.like==true){
                                this.dislikeCount+=1
                                this.likeCount-=1
                                this.dislike=true
                                this.like=false
                                console.log('Like',this.likeCount,'Dislike',this.dislikeCount);
                            }
                            else{
                                console.log('Like',this.likeCount,'Dislike',this.dislikeCount);
                            }
                            break
                        }
                    }
                }
                let data={'user_id':user_id,'product_id':product_id,'like_count':this.likeCount,'dislike_count':this.dislikeCount}
                this.$store.dispatch('sentiment',data)
            },
            ratingChange(rating){
                this.ratingValue=rating
                this.ratingChecked=true
            },
            starHover(rating){
                let ratingSection=this.$refs.ratingSection
                let light_clss='text-yellow-400'
                let dark_clss='text-slate-200'
                for(let star of ratingSection.children){
                    let star_no=star.children[1].children[0].getAttribute("rel")
                    if(star_no<=rating&&star.children[1].children[0].classList.contains(dark_clss)){
                        star.children[1].children[0].classList.replace(dark_clss,light_clss)
                    }
                    if(star_no>rating&&star.children[1].children[0].classList.contains(light_clss)){
                        star.children[1].children[0].classList.replace(light_clss,dark_clss)
                    }
                }
            },
            resetRating(){
                let ratingSection=this.$refs.ratingSection
                let light_clss='text-yellow-400'
                let dark_clss='text-slate-200'
                for(let star of ratingSection.children){
                    if(star.children[1].children[0].classList.contains(light_clss)){
                        star.children[1].children[0].classList.replace(light_clss,dark_clss)
                    }
                }
                if(this.ratingChecked){
                    let rating=this.ratingValue
                    for(let star of ratingSection.children){
                        let star_no=star.children[1].children[0].getAttribute("rel")
                        if(star_no<=rating&&star.children[1].children[0].classList.contains(dark_clss)){
                            star.children[1].children[0].classList.replace(dark_clss,light_clss)
                        }
                        if(star_no>rating&&star.children[1].children[0].classList.contains(light_clss)){
                            star.children[1].children[0].classList.replace(light_clss,dark_clss)
                        }
                    }
                }
            },
            async submitOrder(){    
                let role='customer'
                let user=this.user
                if(!auth.getToken()){
                    let message='Sign in required'
                    this.$router.push({name: 'customer_signin'})
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                if(user.role.toLowerCase()!=role){
                    let message='User with invalid role'
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                if(!this.form.quantity){
                    let message="Oops! 🛒 Forgot to set the quantity!"
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                let data=this.form
                this.$store.dispatch('add_cart',data)
                let message=`${this.product.name} added to cart`
                this.$store.commit('flash',{'show': true,color:'green','message':message})
                this.form.quantity=0
            },
            async submitReview(){
                let data=this.review
                let id=this.$route.params.id
                let validate=await this.v$.$validate()
                let role='customer'
                let user=this.user
                if(!auth.getToken()){
                    let message="Sign in required to post the review"
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                if(user.role.toLowerCase()!=role){
                    let message='User with wrong role'
                    this.$store.commit('flash',{'show': true,color:'red','message':message})
                    return null
                }
                if(validate){
                    this.$store.dispatch('add_review',{data,id})
                }
            },
            async onDelete(){
                let id=this.$route.params.id
                this.$store.dispatch('delete_review',id)
            }
        }
    }
</script>