create table orders (id bigint generated always as identity primary key, status text, total numeric(12, 2));
create table customers (id bigint generated always as identity primary key, tenant_id bigint not null, name text);
