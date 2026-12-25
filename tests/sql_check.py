"""Run the SQL of skills/database-design/references/ on the real engines. The owner of the plugin runs this before a release.

Usage: python3 -B tests/sql_check.py [postgres|mysql|sqlserver|oracle ...]

Each rule file gets a new database with the tables of tests/sql/<engine>.sql. The script runs its correct example and each
example after it. The claims then prove what the text says and no example shows. For postgres it runs only claims: its files
are a copy, and their examples have placeholders and no common tables.

It needs Docker and about 5 GB of images. It removes only the containers that it starts. The engines run at the same time
if Docker has the memory. If not, they wait for each other.
FAIL:  an example does not run, or a claim is not true. Correct the rule file.
ERROR: the engine did not start. Give Docker more memory, or run it again.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

RULES = Path(__file__).resolve().parent.parent / "skills/database-design/references"
TABLES = Path(__file__).resolve().parent / "sql"
PASSWORD = "Check-only-1"  # of a container with no open port
START = 420  # seconds. The image of SQL Server is only for amd64, so it is slow on an ARM computer
HOLD = 6  # seconds that the first session of a claim keeps its locks
# The images do not have these parts, so the script does not run an example that uses them
MISSING = {"sqlserver": ("Full-Text Search", r"fulltext"), "oracle": ("Oracle Text", r"create search index")}


class Claim(NamedTuple):
    text: str
    sql: str
    expect: str  # a regular expression for the output. A statement that must fail gives its error
    setup: str = ""
    first: str = ""  # another session that starts before and holds its locks
    waits: bool = False  # the second session must wait for the first one


class Engine(NamedTuple):
    image: str
    memory: int  # MB
    env: list[str]
    admin: str  # a client that reads SQL from stdin and stops at the first error
    client: str  # the same for the database {db}
    create: str  # makes the database {db}, as the administrator
    claims: list[Claim]
    before: str = ""  # goes before each script


def blocks(name: str, word: str = "Correct") -> list[str]:
    """The SQL of a rule file from its first example with this word."""
    text = (RULES / f"{name}.md").read_text(encoding="utf-8").split(f"**{word} (")[1]
    if word == "Incorrect":
        text = text.split("**Correct (")[0]
    # SQL*Plus does not end a statement when a comment comes after the semicolon
    return [re.sub(r"(?m);[ ]+--.*$", ";", b) for b in re.findall(r"(?ms)^```sql\n(.*?)^```", text)]


def statement(name: str, start: str) -> str:
    """The correct example of a rule file, from the line that starts with this text."""
    code = blocks(name)[0]
    return code[f"\n{code}".index(f"\n{start}") :]


def race(engine: str, queue: str, upsert: str, begin: str, wait: str, show: str = "") -> list[Claim]:
    """The queue and the upsert of an engine, each one in two sessions at the same time."""
    held = lambda sql, end: (
        begin + (sql if "commit;" in sql else sql + "\ncommit;").replace("commit;", f"{wait}\n{end};")
    )
    take, save = statement(f"{engine}/lock-skip-locked", queue), statement(f"{engine}/data-upsert", upsert)
    index = blocks(f"{engine}/lock-skip-locked")[0].removesuffix(take)
    lost = "ORA-00001" if engine == "oracle" else "dark"
    return [
        Claim(
            "a second worker takes the next job and does not wait",
            take + show,
            r"(?m)^\s*2\s*$",
            setup=index,
            first=held(take, "rollback"),
        ),
        Claim(
            f"two upserts of one new key: {lost}",
            f"{save}\nselect value from settings;",
            lost,
            first=held(save, "commit").replace("dbms_session.sleep", "exec dbms_session.sleep"),
            waits=True,
        ),
    ]


ENGINES = {
    "postgres": Engine(
        "postgres:18",
        300,
        [f"POSTGRES_PASSWORD={PASSWORD}"],
        "psql -h 127.0.0.1 -U postgres -X -q -v ON_ERROR_STOP=1",
        "psql -h 127.0.0.1 -U postgres -X -q -A -t -v ON_ERROR_STOP=1 -d {db}",
        "create database {db};",
        [
            Claim(
                "uuidv7() is built in from version 18, and it grows",
                "create table t (id uuid default uuidv7() primary key, n int);\n"
                "insert into t (n) values (1); insert into t (n) values (2); select n from t order by id;",
                r"^1\n2$",
            ),
            Claim(
                "a function in a policy needs the execute right of the role that runs the query",
                "set role authenticated; select count(*) from secrets;",
                "permission denied for function member",
                "drop role if exists authenticated; create role authenticated;\n"
                "create function member(t bigint) returns boolean language sql security definer as 'select t = 7';\n"
                "revoke execute on function member(bigint) from public;\n"
                "create table secrets (team_id bigint); insert into secrets values (7), (8); grant select on secrets to authenticated;\n"
                "alter table secrets enable row level security;\n"
                "create policy p on secrets using ((select member(team_id)));",
            ),
            Claim(
                "with the right, the policy works",
                "set role reader; select count(*) from secrets;",
                r"^1$",
                "create role reader;\n"
                "create function member(t bigint) returns boolean language sql security definer as 'select t = 7';\n"
                "revoke execute on function member(bigint) from public; grant execute on function member(bigint) to reader;\n"
                "create table secrets (team_id bigint); insert into secrets values (7), (8); grant select on secrets to reader;\n"
                "alter table secrets enable row level security;\n"
                "create policy p on secrets using ((select member(team_id)));",
            ),
            Claim(
                "a vacuum permits writes, and a schema change waits for it",
                "select mode from pg_locks where relation = 'orders'::regclass;",
                "ShareUpdateExclusiveLock",
                "insert into orders (total) select 1 from generate_series(1, 200000);",
                "set vacuum_cost_delay = 20; set vacuum_cost_limit = 10; set statement_timeout = '6s';\n"
                "\\set ON_ERROR_STOP 0\nvacuum orders;\n\\q",
            ),
        ],
    ),
    "mysql": Engine(
        "mysql:8.4",
        700,
        [f"MYSQL_ROOT_PASSWORD={PASSWORD}"],
        f"env MYSQL_PWD={PASSWORD} mysql -h 127.0.0.1 -u root",
        f"env MYSQL_PWD={PASSWORD} mysql --default-character-set=utf8mb4 -h 127.0.0.1 -u root -N {{db}}",
        "create database {db};",
        [
            *race(
                "mysql",
                "start transaction",
                "insert into",
                "start transaction;\n",
                f"select sleep({HOLD});",
                "select @id;",
            ),
            Claim(
                "without the index, the first worker locks all jobs",
                statement("mysql/lock-skip-locked", "start transaction") + "select @id;",
                r"(?m)^NULL$",
                first="start transaction;\n"
                f"select id from jobs where status = 'ready' order by run_at limit 1 for update; select sleep({HOLD}); rollback;",
            ),
            Claim(
                "no partial index",
                "create index i on orders (created_at) where status = 'open';",
                "error in your SQL syntax",
            ),
            Claim("no include", "create index i on orders (created_at) include (total);", "error in your SQL syntax"),
            Claim(
                "MySQL creates the index of a foreign key",
                "create table kids (id int, parent bigint unsigned, foreign key (parent) references orders (id));\n"
                "select count(*) from information_schema.statistics\n"
                "where table_schema = database() and table_name = 'kids' and column_name = 'parent';",
                r"^1$",
            ),
            Claim(
                "a new foreign key copies the table",
                "alter table orders add foreign key (customer_id) references customers (id), algorithm = inplace;",
                "ALGORITHM=INPLACE is not supported",
            ),
            Claim(
                "a new column type copies the table",
                "alter table orders modify status int, algorithm = inplace;",
                "ALGORITHM=INPLACE is not supported",
            ),
            Claim(
                "no foreign key on a partitioned table",
                "create table p (id bigint unsigned, foreign key (id) references orders (id)) partition by key (id) partitions 2;",
                "Foreign keys are not yet supported in conjunction with partitioning",
            ),
            Claim(
                "a boolean takes 2", "create table b (x boolean); insert into b values (2); select x from b;", r"^2$"
            ),
            Claim(
                "a unique index ignores case and accents",
                "create table c (x varchar(9) unique); insert into c values ('e'), ('É');",
                "Duplicate entry",
            ),
            Claim(
                "a schema change commits",
                "start transaction; insert into accounts values (3, 1); create table e (x int); rollback;\n"
                "select count(*) from accounts;",
                r"^3$",
            ),
            Claim(
                "get_lock stays after the transaction",
                "start transaction; select get_lock('x', 0); commit; select is_used_lock('x') is not null;",
                r"^1\n1$",
            ),
            Claim(
                "no index range for a comparison of two columns",
                "explain format=json select id from orders where (created_at, id) > ('2027-01-15', 5);",
                r'"access_type": "index"',
                "create index i on orders (created_at, id);",
            ),
            Claim(
                "an upsert on a table with two unique keys changes the wrong row",
                "insert into two values (1, 20, 'new') on duplicate key update v = 'new';\nselect a from two where v = 'new';",
                r"^1$",
                "create table two (a int unique, b int unique, v varchar(9)); insert into two values (1, 10, 'x'), (2, 20, 'y');",
            ),
        ],
    ),
    "sqlserver": Engine(
        "mcr.microsoft.com/mssql/server:2025-latest",
        2000,
        ["ACCEPT_EULA=Y", f"MSSQL_SA_PASSWORD={PASSWORD}"],
        f"/opt/mssql-tools18/bin/sqlcmd -C -S 127.0.0.1 -U sa -P {PASSWORD} -b",
        f"/opt/mssql-tools18/bin/sqlcmd -C -S 127.0.0.1 -U sa -P {PASSWORD} -d {{db}} -b -I -h -1 -W",
        "create database {db};",
        [
            *race(
                "sqlserver",
                "with next_job",
                "set xact_abort",
                "begin transaction;\n",
                f"waitfor delay '00:00:{HOLD:02}';",
            ),
            Claim(
                "the claim of a job also runs with read_committed_snapshot",
                statement("sqlserver/lock-skip-locked", "with next_job"),
                r"(?m)^1\s*$",
                "alter database current set read_committed_snapshot on with rollback immediate;",
            ),
            Claim(
                "a unique index permits one null",
                "create table n (x int unique); insert into n values (null), (null);",
                "duplicate key",
            ),
            Claim(
                "a uniqueidentifier sorts by its last bytes",
                "select 'last' where cast('01900000-0000-7000-8000-0000000000ff' as uniqueidentifier)"
                " > cast('01910000-0000-7000-8000-000000000001' as uniqueidentifier);",
                "last",
            ),
            Claim(
                "no index for a foreign key",
                "create table kids (id int, parent bigint references orders (id));\n"
                "select count(*) from sys.indexes where object_id = object_id('kids') and index_id > 0;",
                r"^0\s*$",
            ),
            Claim(
                "no second cascade path",
                "create table a (id int primary key);\n"
                "create table b (id int primary key, a int references a on delete cascade);\n"
                "create table c (a int references a on delete cascade, b int references b on delete cascade);",
                "multiple cascade paths",
            ),
            Claim(
                "a constraint with nocheck is not trusted",
                "alter table orders with nocheck add constraint few check (total < 9999999);\n"
                "select is_not_trusted from sys.check_constraints where name = 'few';",
                r"^1\s*$",
            ),
            Claim(
                "a schema change can roll back",
                "begin transaction; create table z (x int); rollback; select isnull(object_id('z'), 0);",
                r"^0\s*$",
            ),
            Claim(
                "the policy also limits the owner, and refuses a row of another tenant",
                "exec sp_set_session_context N'tenant_id', 7; select count(*) from customers;\n"
                "insert into customers (tenant_id, name) values (8, N'x');",
                r"(?s)^1\b.*block predicate",
                blocks("sqlserver/security-rls-basics")[0],
            ),
        ],
        before="set nocount on;\ngo\n",
    ),
    "oracle": Engine(
        "gvenzl/oracle-free:slim",
        1700,
        [f"ORACLE_PASSWORD={PASSWORD}"],
        "sqlplus -s -l / as sysdba",
        f'sqlplus -s -l {{db}}/"{PASSWORD}"@127.0.0.1/FREEPDB1',
        "alter session set container = FREEPDB1;\n"
        f'create user {{db}} identified by "{PASSWORD}";\n'
        "grant dba, unlimited tablespace to {db};\n"
        "grant execute on sys.dbms_lock to {db};\ngrant execute on sys.dbms_rls to {db};\n"
        "grant select on sys.v_$session to {db};\n",
        [
            *race(
                "oracle",
                "declare",
                "merge into",
                "",
                f"dbms_session.sleep({HOLD});",
                "\nselect id from jobs where status = 'running';",
            ),
            Claim(
                "rownum = 1 can select only a locked row",
                blocks("oracle/lock-skip-locked", "Incorrect")[0].replace("select id", "select 'found'"),
                r"^$",
                first=f"begin\n  update jobs set run_at = run_at where id = 1;\n  dbms_session.sleep({HOLD});\n  rollback;\nend;\n/",
            ),
            Claim("no partial index", blocks("oracle/query-partial-indexes", "Incorrect")[0], r"ORA-\d+"),
            Claim("an empty text is null", "select nvl('', 'null') from dual;", "null"),
            Claim(
                "no time zone in a primary key", "create table z (t timestamp with time zone primary key);", "ORA-02329"
            ),
            Claim(
                "no index for a foreign key",
                "create table kids (id int, parent number(19) references orders (id));\n"
                "select count(*) from user_ind_columns where table_name = 'KIDS';",
                r"^\s*0\s*$",
            ),
            Claim(
                "a schema change commits",
                "insert into accounts values (3, 1);\ncreate table e (x int);\nrollback;\nselect count(*) from accounts;",
                r"^\s*3\s*$",
            ),
            Claim(
                "the length of a varchar2 is in bytes by default",
                "select value from v$parameter where name = 'nls_length_semantics';",
                "BYTE",
            ),
            Claim(
                "the policy shows only the rows of the tenant, and refuses a row of another one",
                "exec dbms_session.set_identifier('7')\nselect 'rows ' || count(*) from customers;\n"
                "insert into customers (tenant_id, name) values (8, 'x');",
                r"(?s)rows 1.*ORA-28115",
                blocks("oracle/security-rls-basics")[0],
            ),
        ],
        before="whenever sqlerror exit failure\nset heading off feedback off define off serveroutput off linesize 200\n",
    ),
}


class Memory:
    """The engines share the memory of Docker. One that needs more than all of it still runs, but alone."""

    def __init__(self, total: int) -> None:
        self.total, self.free, self.change = total, total, threading.Condition()

    def take(self, need: int) -> int:
        need = min(need, self.total)
        with self.change:
            self.change.wait_for(lambda: self.free >= need)
            self.free -= need
        return need

    def give(self, need: int) -> None:
        with self.change:
            self.free += need
            self.change.notify_all()


def docker(*args: str, stdin: str | None = None, timeout: float = 120) -> tuple[bool, str]:
    try:
        p = subprocess.run(["docker", *args], input=stdin, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return False, f"no answer in {timeout} seconds"
    return p.returncode == 0, (p.stdout + p.stderr).strip()


class Server:
    """One engine in a container."""

    def __init__(self, name: str) -> None:
        self.name, self.engine, self.databases = name, ENGINES[name], 0
        self.tables = (TABLES / f"{name}.sql").read_text(encoding="utf-8")
        # If the memory of Docker ends, the system stops this container and no other one
        limits = ["--memory", f"{self.engine.memory}m", "--oom-score-adj", "1000"]
        env = [a for v in self.engine.env for a in ("-e", v)]
        self.box = f"sql-check-{name}-{os.getpid()}"
        self.started, self.error = docker(
            "run", "-d", "--name", self.box, *limits, *env, self.engine.image, timeout=900
        )

    def run(self, sql: str, client: str) -> tuple[bool, str]:
        return docker("exec", "-i", self.box, "sh", "-c", client, stdin=f"{self.engine.before}{sql}\n")

    def database(self) -> str | None:
        """A new database with the tables of the engine."""
        self.databases += 1
        db = f"check{self.databases}"
        ok, out = self.run(self.engine.create.format(db=db), self.engine.admin)
        ok, out = self.run(self.tables, self.engine.client.format(db=db)) if ok else (ok, out)
        self.error = out
        return db if ok else None

    def ready(self) -> bool:
        end = time.monotonic() + START
        while self.started and time.monotonic() < end:
            if self.database():
                return True
            if docker("inspect", "-f", "{{.State.Running}}", self.box)[1] != "true":
                return False
            time.sleep(2)
        return False

    def example(self, path: Path) -> list[str]:
        name = f"{self.name}/{path.stem}"
        part, words = MISSING.get(self.name, ("", "$^"))
        code = blocks(name)
        kept = [b for b in code if not re.search(words, b)]
        skipped = [f"SKIP  {name}: the image has no {part}"] if kept != code else []
        db = self.database()
        # Each block is a batch of its own
        sql = ("\ngo\n" if self.name == "sqlserver" else "\n").join(kept)
        ok, out = self.run(sql, self.engine.client.format(db=db)) if db else (False, self.error)
        return skipped if ok else [*skipped, f"FAIL  {name}: {out[-500:]}"]

    def claim(self, c: Claim) -> list[str]:
        db = self.database()
        if not db:
            return [f"FAIL  {self.name}, claim: {c.text}: {self.error[-400:]}"]
        client = self.engine.client.format(db=db)
        if c.setup and not (done := self.run(c.setup, client))[0]:
            return [f"FAIL  {self.name}, setup of the claim: {c.text}: {done[1][-400:]}"]
        with ThreadPoolExecutor(1) as other:
            first = other.submit(self.run, c.first, client) if c.first else None
            if first:
                time.sleep(HOLD / 2)
            asked = time.monotonic()
            _, out = self.run(c.sql, client)
            waited = first is not None and time.monotonic() - asked > HOLD / 2 - 1
        if first and not first.result()[0]:
            return [f"FAIL  {self.name}, claim: {c.text}: the first session failed: {first.result()[1][-400:]}"]
        if re.search(c.expect, out) and (first is None or waited == c.waits):
            return []
        return [f"FAIL  {self.name}, claim: {c.text}: {out[-400:]!r}, waited: {waited}"]


def check(name: str, memory: Memory) -> list[str]:
    need, begin = memory.take(ENGINES[name].memory), time.monotonic()
    server = Server(name)
    try:
        if not server.ready():
            return [
                f"ERROR {name}: it did not start. {server.error[-300:]}\n{docker('logs', '--tail', '5', server.box)[1]}"
            ]
        started = time.monotonic() - begin
        files = [] if name == "postgres" else sorted((RULES / name).glob("*.md"))
        found = [line for f in files for line in server.example(f)]
        found += [line for c in server.engine.claims for line in server.claim(c)]
        print(
            f"{name}: {len(files)} rule files, {len(server.engine.claims)} claims, "
            f"start {started:.0f} s, all {time.monotonic() - begin:.0f} s",
            flush=True,
        )
        return found
    finally:
        docker("rm", "-f", "-v", server.box)
        memory.give(need)


def main(names: list[str]) -> int:
    if unknown := set(names) - set(ENGINES):
        print(f"unknown engine: {', '.join(sorted(unknown))}")
        return 2
    ok, total = docker("info", "--format", "{{.MemTotal}}")
    if not ok:
        print(f"Docker does not run: {total}")
        return 2
    memory = Memory(int(int(total) / 1e6 * 0.7))  # the rest is for the other containers
    names = names or list(ENGINES)
    with ThreadPoolExecutor(len(names)) as pool:
        found = [line for lines in pool.map(lambda n: check(n, memory), names) for line in lines]
    problems = [line for line in found if not line.startswith("SKIP")]
    print("\n".join([*found, f"{len(problems)} problems in {len(names)} engines"]))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
