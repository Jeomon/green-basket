'''Fill an empty database with a small grocery catalog and a demo customer.

    python seed.py

Safe to run twice: it only adds what is missing.
'''
from datetime import date,datetime,timedelta
from secrets import token_hex
from application import app,db,bcrypt,user_datastore
from category.models import Category
from product.models import Product
from agent import services

DEMO_PASSWORD='demo123'
CUSTOMER_EMAIL='asha@greenbasket.local'
MANAGER_EMAIL='manager@greenbasket.local'

CATEGORIES=[('Vegetables','yes','yes'),('Fruits','yes','yes'),('Dairy','yes','yes'),
            ('Bakery','yes','yes'),('Pantry','yes','yes'),('Beverages','yes','yes'),('Meat','yes','no')]

# name, category, supplier, origin, unit, price (INR), discount %, stock, description
PRODUCTS=[
    ('Tomato','Vegetables','Nandi Farms','Karnataka','Kg',40,0,60,'Ripe red tomatoes.'),
    ('Onion','Vegetables','Nashik Growers','Maharashtra','Kg',35,0,80,'Dry red onions.'),
    ('Potato','Vegetables','Agra Farms','Uttar Pradesh','Kg',30,0,90,'All-purpose potatoes.'),
    ('Spinach','Vegetables','Green Leaf Co','Karnataka','Bunch',25,0,40,'Fresh leaf spinach.'),
    ('Broccoli','Vegetables','Ooty Fresh','Tamil Nadu','Kg',120,10,15,'Crisp broccoli crowns.'),
    ('Banana','Fruits','Theni Farms','Tamil Nadu','Dozen',60,0,50,'Robusta bananas.'),
    ('Gala Apple','Fruits','Kashmir Orchards','Jammu and Kashmir','Kg',180,15,30,'Sweet Gala apples.'),
    ('Mango','Fruits','Ratnagiri Co-op','Maharashtra','Kg',150,0,25,'Alphonso mangoes.'),
    ('Full Cream Milk','Dairy','Nandini','Karnataka','Litre',56,0,100,'Pasteurised full cream milk.'),
    ('Curd','Dairy','Nandini','Karnataka','500 g',35,0,70,'Fresh set curd.'),
    ('Paneer','Dairy','Amul','Gujarat','200 g',90,5,40,'Soft paneer block.'),
    ('Butter','Dairy','Amul','Gujarat','100 g',58,0,60,'Salted table butter.'),
    ('Whole Wheat Bread','Bakery','Daily Oven','Karnataka','Loaf',45,0,35,'Sliced whole wheat loaf.'),
    ('Basmati Rice','Pantry','India Gate','Haryana','Kg',140,10,50,'Aged basmati rice.'),
    ('Toor Dal','Pantry','Tata Sampann','Karnataka','Kg',165,0,45,'Unpolished toor dal.'),
    ('Sunflower Oil','Pantry','Fortune','Gujarat','Litre',150,5,30,'Refined sunflower oil.'),
    ('Sugar','Pantry','Madhur','Maharashtra','Kg',48,0,70,'Fine grain sugar.'),
    ('Tea Powder','Beverages','Tata Tea','Assam','250 g',130,0,40,'Strong CTC tea.'),
    ('Filter Coffee','Beverages','Coorg Coffee','Karnataka','250 g',210,0,30,'Medium roast, chicory blend.'),
    ('Eggs','Meat','Suguna','Telangana','Dozen',84,0,45,'Farm eggs, dozen.'),
]

def make_user(email,first,last,role_name,password,**extra):
    if user_datastore.find_user(email=email):
        return user_datastore.find_user(email=email)
    role=user_datastore.find_role(role_name)
    user=user_datastore.create_user(
        fs_uniquifier=token_hex(10),first_name=first,last_name=last,profile_image='default.png',gender=None,dob=None,
        address='12 MG Road, Bengaluru',mobile_no=9000000000,pin_code=560001,email=email,
        password=bcrypt.generate_password_hash(password),signin_date=date.today(),active=True,
        roles=[role],products=[],**extra)
    db.session.commit()
    return user

def seed():
    with app.app_context():
        manager=make_user(MANAGER_EMAIL,'Store','Manager','Manager',DEMO_PASSWORD)
        customer=make_user(CUSTOMER_EMAIL,'Asha','Rao','Customer',DEMO_PASSWORD)
        by_name={}
        for name,consumable,vegetarian in CATEGORIES:
            category=Category.query.filter_by(name=name).first()
            if category is None:
                category=Category(name,consumable,vegetarian)
                db.session.add(category)
            by_name[name]=category
        db.session.commit()
        expiry=datetime.combine(date.today()+timedelta(days=60),datetime.min.time())
        added=0
        for name,category,supplier,origin,unit,price,discount,stock,description in PRODUCTS:
            if Product.query.filter_by(name=name).first():
                continue
            db.session.add(Product(name=name,product_image='no-image.png',supplier=supplier,origin=origin,
                                   description=description,expiry_date=expiry,inventory=stock,unit=unit,price=price,
                                   discount=discount,category=by_name[category],user=manager))
            added+=1
        db.session.commit()
        wallet=services.get_wallet(customer.id)
        if wallet.balance_paise==0:
            services.top_up(customer,services.to_paise(2000))
        db.session.commit()
        print(f'seeded: {added} products added; customer {CUSTOMER_EMAIL} / {DEMO_PASSWORD}; manager {MANAGER_EMAIL} / {DEMO_PASSWORD}')

if __name__=='__main__':
    seed()
