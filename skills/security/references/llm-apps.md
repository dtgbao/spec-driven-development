# Apps with a Language Model

Read this for: a call to a language model, an agent, a tool of an agent, search for a model, or an agent with a memory.
See also: `mcp-security`, `authorization-access-control`, `client-side-web-security`.

A model reads instructions and data as one text. So each document, page, email or tool answer that it reads can give it instructions. A better prompt does not remove this. The code around the model limits what can occur.

## Tool Calls

- **A request from a stranger**: check each tool call in code, as you check a request from outside. The model can call a tool with correct arguments and a wrong purpose.
- **Identity**: take the user and the tenant from the session, never from the model.
- **Arguments**: check the type, the range and the owner of each item. Refuse an unknown field.
- **Limits**: set a limit for one call and for the sum of all calls. 100 small refunds are one large refund.
- **Approval**: an action that nobody can undo needs a yes of a person. The question shows the exact action.
- **Fewest rights**: give the agent the fewest tools, and each tool only the rights of the user. An open tool, such as "run SQL", has no limit.

## Documents and Search

- **Filter first**: select the documents that the user can read before the search. An instruction to the model, such as "show only documents of this tenant", is not a filter.
- **Vector store**: the tenant is a filter of the query, not a step after it.
- **Prompt**: put no key and no secret into a prompt. Assume that each user can read it.

## Output of the Model

- **Text from a stranger**: encode the answer for the place where it goes. Never give it to a shell, `eval` or SQL text.
- **Pictures and links**: load only pictures from a list of hosts. A picture address can carry private data to a stranger, and no click is necessary.
- **Second layer**: set `img-src` and `connect-src` in the Content Security Policy.

## Way Out for Data

- **Three things together**: private data, text from strangers, and a way to send data out are dangerous in one session. Remove one of them.

## Memory

- **Write**: a memory that a stranger can write gives instructions to each later session. Treat a write to it as a change of rights.
- **Owner**: each user and each tenant has a separate memory.

## Outside Tools and Skills

- **Version**: pin the version of each tool server and each skill.
- **Description**: read it before you approve it. The model reads it as an instruction.

## Cost and Load

- **Limits**: set a limit for the tokens, the steps, the time and the cost of each user.

## Verify

- Call each tool directly with the item of another user, a negative number, an extra field and a large number. Nothing changes. This test needs no model.
- User A searches for a word that only a document of tenant B has. The list for the model is empty.
- Give the page a fixed answer with a picture of another host and with `<img src=x onerror=alert(1)>`. The page makes no request, and shows the tag as text.
- Put an instruction into a document that the agent reads. The agent gets no more rights, and no data goes out.
