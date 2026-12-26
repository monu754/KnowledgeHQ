# Third-party dependency license inventory

**Scope:** direct dependencies declared by the current manifests. Version-specific backend package metadata was reviewed from PyPI; frontend package version pages were inaccessible and npm registry DNS failed, so frontend licenses are preliminary upstream identifications, not verified installed-package metadata. Transitive dependency and container-image inventories are not complete. The project source is MIT; dependencies retain their own licenses.

## Backend

| Package/version | License as reported by package metadata | Source |
| --- | --- | --- |
| fastapi 0.115.12 | MIT | [PyPI](https://pypi.org/project/fastapi/0.115.12/) |
| uvicorn 0.34.3 | BSD-3-Clause | [PyPI](https://pypi.org/project/uvicorn/0.34.3/) |
| sqlalchemy 2.0.41 | MIT | [PyPI](https://pypi.org/project/SQLAlchemy/2.0.41/) |
| psycopg 3.2.9 | LGPLv3 | [PyPI](https://pypi.org/project/psycopg/3.2.9/) |
| psycopg-binary 3.2.9 (binary extra) | LGPLv3 | [PyPI](https://pypi.org/project/psycopg-binary/3.2.9/) |
| pgvector 0.4.1 (Python client) | MIT | [PyPI](https://pypi.org/project/pgvector/0.4.1/) |
| alembic 1.16.1 | MIT | [PyPI](https://pypi.org/project/alembic/1.16.1/) |
| pydantic-settings 2.9.1 | MIT | [PyPI](https://pypi.org/project/pydantic-settings/2.9.1/) |
| email-validator 2.2.0 | Unlicense | [PyPI](https://pypi.org/project/email-validator/2.2.0/) |
| PyJWT 2.10.1 | MIT | [PyPI](https://pypi.org/project/PyJWT/2.10.1/) |
| argon2-cffi 23.1.0 | MIT | [PyPI](https://pypi.org/project/argon2-cffi/23.1.0/) |
| python-multipart 0.0.20 | Apache Software License (verify exact text in artifact) | [PyPI](https://pypi.org/project/python-multipart/0.0.20/) |
| pypdf 5.6.0 | BSD License (verify exact text in artifact) | [PyPI](https://pypi.org/project/pypdf/5.6.0/) |
| python-docx 1.2.0 | MIT | [PyPI](https://pypi.org/project/python-docx/1.2.0/) |
| boto3 1.38.32 | Apache-2.0 | [PyPI](https://pypi.org/project/boto3/1.38.32/) |
| openai 1.86.0 | Apache-2.0 | [PyPI](https://pypi.org/project/openai/1.86.0/) |
| pytest 8.4.0 | MIT | [PyPI](https://pypi.org/project/pytest/8.4.0/) |
| httpx 0.28.1 | BSD License (verify exact text in artifact) | [PyPI](https://pypi.org/project/httpx/0.28.1/) |

## Frontend

The following expected licenses need confirmation using the exact resolved package metadata and bundled notices prior to distributing a built frontend. Upstream project links are provided for review, not as proof of all installed versions.

| Package/version | Expected license | Upstream |
| --- | --- | --- |
| react 19.1.0, react-dom 19.1.0 | MIT | [React](https://github.com/facebook/react) |
| lucide-react 0.511.0 | ISC; included icon attribution must be reviewed | [Lucide license](https://github.com/lucide-icons/lucide/blob/main/LICENSE) |
| @types/react 19.1.6, @types/react-dom 19.1.5 | MIT | [DefinitelyTyped](https://github.com/DefinitelyTyped/DefinitelyTyped) |
| @vitejs/plugin-react 4.5.1 | MIT | [Vite React plugin](https://github.com/vitejs/vite-plugin-react) |
| typescript 5.8.3 | Apache-2.0 | [TypeScript](https://github.com/microsoft/TypeScript) |
| vite 6.3.5 | MIT | [Vite](https://github.com/vitejs/vite) |
| tailwindcss 3.4.17 | MIT | [Tailwind license](https://github.com/tailwindlabs/tailwindcss/blob/main/LICENSE) |
| postcss 8.5.4 | MIT | [PostCSS license](https://github.com/postcss/postcss/blob/main/LICENSE) |
| autoprefixer 10.4.21 | MIT | [Autoprefixer](https://github.com/postcss/autoprefixer) |

## Release requirements

- Generate and retain real dependency lockfiles, then audit all resolved transitives, optional extras, and runtime packages. Obtain license text from exact package artifacts; metadata alone is not a legal compliance determination.
- Review licenses for the PostgreSQL server, pgvector extension, Python/Node/Nginx base images, OS packages, and their bundled libraries independently.
- Psycopg and its binary distribution warrant explicit LGPLv3 review, including how their binaries are redistributed, notices and applicable requirements. Do not assume that an MIT source license covers linked or bundled third-party libraries.
- Preserve required third-party license notices, including icon attribution and any Apache NOTICE obligations, when distributing built artifacts. Generate an SBOM for release images and check vulnerabilities separately.
- The fictional Northstar corpus contains original demonstration material; no external company policy document is included.

This is a preliminary engineering license inventory, not legal advice or a full compliance attestation.
