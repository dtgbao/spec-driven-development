create table customers (id bigint identity primary key, tenant_id bigint not null, name nvarchar(200) not null, email nvarchar(320));
create table products (id bigint identity primary key, name nvarchar(200) not null, price decimal(12, 2) not null, attributes nvarchar(max));
create table orders (id bigint identity primary key, customer_id bigint not null, status varchar(20) not null default 'open', total decimal(12, 2) not null default 0, created_at datetime2(3) not null default sysutcdatetime());
create table articles (id bigint identity constraint articles_pk primary key, title nvarchar(200) not null, content nvarchar(max) not null);
create table events (id bigint identity primary key, user_id bigint not null, action varchar(40) not null, created_at datetime2(3) not null default sysutcdatetime());
create table settings (user_id bigint, name varchar(80), value nvarchar(400) not null, primary key (user_id, name));
create table accounts (id bigint primary key, balance decimal(12, 2) not null);
create table jobs (id bigint identity primary key, status varchar(20) not null default 'ready', run_at datetime2(3) not null default sysutcdatetime());
go
insert into customers (tenant_id, name, email) values (7, N'Ann', N'a@example.com'), (8, N'Bob', N'b@example.com');
insert into products (name, price, attributes) values (N'Shoe', 80, N'{"brand": "Nike"}');
insert into orders (customer_id) values (1), (2);
insert into accounts values (1, 500), (2, 500);
insert into jobs (status) values ('ready'), ('ready');
go
