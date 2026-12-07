from django.db import migrations, models
import django.utils.timezone


STARTER_PAGES = [
    {
        "page_type": "privacy-policy",
        "title": "Privacy Policy",
        "slug": "privacy-policy",
        "summary": "A draft explaining how ARBEOX handles information submitted through this website.",
        "content": """DRAFT — REVIEW REQUIRED BEFORE PUBLICATION

1. About this policy
This draft is intended for the ARBEOX website. Replace or confirm every statement against the company's actual data practices before publishing.

2. Information you may provide
Visitors may submit information such as their name, email address, phone number, project details and message through website enquiry forms. Job applicants may submit contact details and resume information through career forms.

3. How information may be used
Information submitted through the website may be used to respond to enquiries, discuss requested services, assess applications, provide requested updates and maintain website security.

4. Sharing and service providers
Do not publish this section until ARBEOX has identified the hosting, email, analytics, storage, security and other providers that may process visitor information. Add the relevant provider names, purposes and safeguards.

5. Retention and security
Specify the actual retention periods and security practices used by ARBEOX. Information should be retained only for documented business or legal purposes and protected with appropriate safeguards.

6. Your choices and requests
Add the verified process and contact details for privacy requests, correction, withdrawal of consent where applicable, grievance handling and other rights available under applicable law.

7. Children
State the actual approach to information relating to children and implement any safeguards required by applicable law.

8. Changes to this policy
Explain how updates will be published and how the effective date will be shown.

9. Contact
Privacy contact: [ADD VERIFIED PRIVACY CONTACT EMAIL AND POSTAL ADDRESS].

This is a starter draft, not legal advice or a statement that ARBEOX currently follows any particular practice. Complete a legal and operational review before publication.""",
    },
    {
        "page_type": "terms-and-conditions",
        "title": "Terms & Conditions",
        "slug": "terms-and-conditions",
        "summary": "Draft website-use terms. Individual project agreements should separately define project scope and commercial terms.",
        "content": """DRAFT — REVIEW REQUIRED BEFORE PUBLICATION

1. About these terms
These draft terms are intended to describe use of the ARBEOX website. Confirm the correct legal entity name, registered address and governing-law details before publishing.

2. Website use
Visitors should use this website lawfully and must not attempt to disrupt, damage, gain unauthorised access to, or misuse the website or its services.

3. Website information
Website descriptions are general information. A specific proposal, statement of work or signed agreement should define the services ARBEOX will deliver to a client.

4. Project scope and changes
Each client engagement should document deliverables, assumptions, milestones, acceptance criteria, dependencies and the process for approving changes.

5. Fees and payment
Do not rely on this draft for payment obligations. Each proposal or signed agreement must specify fees, taxes, payment milestones, due dates and any applicable late-payment terms.

6. Intellectual property
Ownership, licences, third-party components, open-source software, pre-existing materials and transfer of deliverables must be expressly agreed in the applicable client contract.

7. Confidentiality and data
Confidential information and personal data must be handled under the applicable signed agreement and relevant privacy terms.

8. Third-party services
The website or a project may rely on third-party platforms and services. Their own terms may apply.

9. Disclaimers and liability
Any warranty exclusions, liability limits and remedies must be drafted for the actual services and reviewed for enforceability under applicable law.

10. Suspension or termination
Project suspension and termination rights, consequences and payment for completed work should be set out in the relevant client agreement.

11. Governing law and disputes
[ADD VERIFIED GOVERNING LAW, JURISDICTION AND DISPUTE-RESOLUTION TERMS AFTER LEGAL REVIEW.]

12. Contact
[ADD VERIFIED LEGAL ENTITY NAME, ADDRESS AND CONTACT EMAIL.]

This is a starter draft only. It does not replace a signed project agreement and must be legally reviewed before publication.""",
    },
    {
        "page_type": "cookie-policy",
        "title": "Cookie Policy",
        "slug": "cookie-policy",
        "summary": "Draft information about cookies and similar technologies. Confirm actual website tracking before publishing.",
        "content": """DRAFT — REVIEW REQUIRED BEFORE PUBLICATION

1. What cookies are
Cookies are small files stored on a visitor's device. Similar technologies may store or access information for functionality, analytics, preferences or advertising.

2. Technologies used on this website
Before publishing, audit the live website and list every cookie and similar technology, its provider, purpose, duration and category. Do not claim that ARBEOX uses or does not use analytics, advertising or tracking cookies until verified.

3. Essential technologies
Describe only the technologies genuinely required for security, navigation, form handling or other requested website functions.

4. Analytics and preferences
If analytics or preference tools are used, identify them and explain their purpose and the choices available to visitors.

5. Managing preferences
Explain how visitors can manage non-essential cookies and how browser settings can be used to remove or block cookies. Implement any consent mechanism required by applicable law before using non-essential technologies.

6. Updates
Record the date of changes to this policy.

7. Contact
[ADD VERIFIED PRIVACY CONTACT EMAIL.]

This is a starter draft. Complete a cookie and third-party script audit and legal review before publication.""",
    },
    {
        "page_type": "disclaimer",
        "title": "Disclaimer",
        "slug": "disclaimer",
        "summary": "Draft clarification about general website information, third-party links and project-specific advice.",
        "content": """DRAFT — REVIEW REQUIRED BEFORE PUBLICATION

1. General information
Information on this website is provided for general informational purposes. It should not be treated as a project proposal, technical specification, guarantee or professional advice for a particular situation.

2. No automatic project commitment
Viewing this website or submitting an enquiry does not by itself create a client engagement. Services, deliverables, timelines and fees should be confirmed in a written proposal or signed agreement.

3. Technology and results
Technology outcomes depend on project requirements, third-party platforms, infrastructure, integrations and other factors. Any performance, availability or business outcome must be assessed against the specific project scope.

4. Third-party websites and services
Links to third-party websites or services are provided for convenience. Their content, availability, security and practices are controlled by those third parties.

5. Accuracy and updates
ARBEOX should review website content periodically. Confirm any factual statements, credentials, case studies and claims before publication.

6. Contact
[ADD VERIFIED COMPANY CONTACT EMAIL AND ADDRESS.]

This draft must be reviewed and adapted to ARBEOX's actual services and applicable law before publication.""",
    },
    {
        "page_type": "refund-cancellation-policy",
        "title": "Refund & Cancellation Policy",
        "slug": "refund-cancellation-policy",
        "summary": "Draft policy framework. Project-specific refund and cancellation terms must be agreed in writing before payment.",
        "content": """DRAFT — REVIEW REQUIRED BEFORE PUBLICATION

1. Scope
This draft concerns enquiries and potential software development engagements. The signed proposal, statement of work or client agreement must define the applicable commercial terms.

2. Before a project starts
Specify whether any discovery fee, booking amount, advance or third-party expense is payable, when work begins and which amounts, if any, are refundable.

3. Cancellation by a client
The applicable agreement should explain how a client may request cancellation, the required notice, charges for work already completed, committed costs and treatment of unused amounts.

4. Cancellation or delay by ARBEOX
The client agreement should explain the process if ARBEOX cannot proceed, including project handover, outstanding deliverables and any refund or credit that may apply.

5. Change of scope
Additional features, revisions or changed requirements may affect cost and timelines. Changes should be approved in writing before the additional work begins.

6. Refund requests
[ADD VERIFIED REQUEST METHOD, CONTACT EMAIL, REQUIRED DETAILS AND PROCESSING TIMELINE.]

7. Statutory rights
Nothing in this policy is intended to exclude rights or remedies that cannot lawfully be excluded under applicable law.

8. Contact
[ADD VERIFIED COMPANY NAME, ADDRESS AND BILLING/CONTACT EMAIL.]

Do not publish this draft as a final refund promise. Set actual commercial rules with the leadership team and obtain legal review first.""",
    },
]


def seed_draft_pages(apps, schema_editor):
    LegalPage = apps.get_model("core", "LegalPage")
    for page in STARTER_PAGES:
        LegalPage.objects.get_or_create(
            page_type=page["page_type"],
            defaults={
                **page,
                "is_published": False,
                "show_in_footer": False,
                "display_order": 0,
            },
        )


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0013_service_detail_admin_content"),
    ]

    operations = [
        migrations.CreateModel(
            name="LegalPage",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("page_type", models.SlugField(choices=[("privacy-policy", "Privacy Policy"), ("terms-and-conditions", "Terms & Conditions"), ("cookie-policy", "Cookie Policy"), ("disclaimer", "Disclaimer"), ("refund-cancellation-policy", "Refund & Cancellation Policy")], max_length=80, unique=True)),
                ("title", models.CharField(max_length=180)),
                ("slug", models.SlugField(max_length=180, unique=True)),
                ("summary", models.CharField(blank=True, max_length=300)),
                ("content", models.TextField(blank=True, help_text="Plain text policy content. Use headings and paragraphs; HTML is not rendered.")),
                ("seo_title", models.CharField(blank=True, max_length=220)),
                ("seo_description", models.CharField(blank=True, max_length=300)),
                ("effective_date", models.DateField(blank=True, null=True)),
                ("is_published", models.BooleanField(default=False, help_text="Only published pages are accessible to public visitors.")),
                ("show_in_footer", models.BooleanField(default=False, help_text="Show this published page in the website footer.")),
                ("display_order", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"verbose_name": "Legal Page", "verbose_name_plural": "Legal Pages", "ordering": ["display_order", "title"]},
        ),
        migrations.RunPython(seed_draft_pages, migrations.RunPython.noop),
    ]
