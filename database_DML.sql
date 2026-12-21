USE ahly_simple;
INSERT INTO users(full_name,email,password_hash,address,role) VALUES
('Store Admin','admin@alahly.test','pbkdf2:sha256:600000$alAhlyAdminSalt$8bdf9c7b1638222dd0ded9477bb10c58d6495e8b6a012f368e342294df52c0af','Cairo, Egypt','admin'),
('Mariam Hassan','mariam@example.com','pbkdf2:sha256:600000$alAhlyCustomerSalt$91948991e63ec4ad1b52523a96be1f2c8de43de09a3592172376f84ef7c89514','Alexandria, Egypt','customer'),
('Omar Ali','omar@example.com','pbkdf2:sha256:600000$alAhlyCustomerSalt$91948991e63ec4ad1b52523a96be1f2c8de43de09a3592172376f84ef7c89514','Giza, Egypt','customer');

INSERT INTO suppliers(name) VALUES ('Red Line Sportswear'), ('Cairo Fan Goods');

INSERT INTO products(name,price,stock,supplier_id) VALUES
('Home Jersey',1450,20,1), ('Away Jersey',1390,12,1),
('Training Shirt',850,4,1), ('Scarf',320,0,2), ('Club Cap',400,10,2);

INSERT INTO promos(code,percent_off,active) VALUES ('AHLY10',10,1), ('OLD20',20,0);
INSERT INTO cart VALUES (2,1,2), (2,5,1);
INSERT INTO restocks(product_id,qty) VALUES (4,20);
INSERT INTO orders(user_id,address,code) VALUES (2,'Alexandria','AHLY10'), (3,'Giza',NULL);
INSERT INTO order_items VALUES (1,1,1,1450), (1,4,1,320), (2,5,1,400);
