# Tutorials

Welcome to the Amatl tutorials! These step-by-step guides will teach you how to build Scroll servers and clients from scratch.

## Learning Path

We recommend following these tutorials in order:

<div class="grid cards" markdown>

-   :material-numeric-1-circle: **[Your First Scroll Server](your-first-server.md)**

    ---

    Set up a complete Scroll server serving static files with language negotiation.

    **You'll learn:**

    - Project structure
    - Server configuration
    - Serving scrolltext files
    - Language variants

-   :material-numeric-2-circle: **[Building a Client](building-a-client.md)**

    ---

    Create an async client application that fetches and processes Scroll content.

    **You'll learn:**

    - ScrollClient API
    - TOFU certificate handling
    - Processing responses
    - Error handling

-   :material-numeric-3-circle: **[Working with Scrolltext](working-with-scrolltext.md)**

    ---

    Parse, manipulate, and convert scrolltext documents programmatically.

    **You'll learn:**

    - Parsing scrolltext
    - Working with the AST
    - Format conversion
    - Link relations

</div>

## Prerequisites

Before starting these tutorials, make sure you have:

- [x] Python 3.10 or higher installed
- [x] Amatl installed (`uv add amatl` or `pip install amatl`)
- [x] Basic familiarity with async/await in Python

## Tutorial Philosophy

These tutorials follow a **learning-oriented** approach:

- Each tutorial builds a complete, working example
- Concepts are introduced gradually with explanations
- Code is provided in full with comments
- Each step builds on the previous one

If you're looking for quick solutions to specific problems, check the [How-To Guides](../how-to/index.md) instead.
