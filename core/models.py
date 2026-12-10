from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.utils.text import slugify
import bleach


class SingletonModel(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Service(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    icon = models.CharField(
        max_length=100, blank=True, help_text="Icon class (e.g., 'fas fa-code')"
    )
    image = models.ImageField(upload_to="services/", blank=True, null=True)
    detail = models.TextField(blank=True, help_text="Optional detailed service content.")
    features = models.TextField(blank=True, help_text="One feature per line. Shown on the service detail page.")
    benefits = models.TextField(blank=True, help_text="One customer benefit per line.")
    process_steps = models.TextField(blank=True, help_text="One delivery step per line.")
    technologies = models.TextField(blank=True, help_text="Comma-separated technologies.")
    faqs = models.TextField(blank=True, help_text="One FAQ per line, formatted as Question | Answer.")
    features = models.TextField(blank=True, help_text="One feature per line. Shown on the service detail page.")
    benefits = models.TextField(blank=True, help_text="One customer benefit per line.")
    process_steps = models.TextField(blank=True, help_text="One delivery step per line.")
    technologies = models.TextField(blank=True, help_text="Technologies separated by commas.")
    faqs = models.TextField(blank=True, help_text="One FAQ per line, formatted as Question | Answer.")

    # Per-service detail page labels and section visibility, editable from Dashboard > Collections > Services.
    hero_badge = models.CharField(max_length=100, default="Our Services", blank=True)
    about_heading = models.CharField(max_length=160, default="About this service")
    show_about = models.BooleanField(default=True)
    features_eyebrow = models.CharField(max_length=100, default="What we offer")
    features_heading = models.CharField(max_length=160, default="What's included")
    show_features = models.BooleanField(default=True)
    benefits_eyebrow = models.CharField(max_length=100, default="Why ARBEOX")
    benefits_heading = models.CharField(max_length=160, default="Built around your business goals")
    show_benefits = models.BooleanField(default=True)
    process_eyebrow = models.CharField(max_length=100, default="How we work")
    process_heading = models.CharField(max_length=160, default="Our delivery process")
    show_process = models.BooleanField(default=True)
    technologies_eyebrow = models.CharField(max_length=100, default="Our tech stack")
    technologies_heading = models.CharField(max_length=160, default="Technologies we work with")
    show_technologies = models.BooleanField(default=True)
    faq_eyebrow = models.CharField(max_length=100, default="FAQs")
    faq_heading = models.CharField(max_length=160, default="Frequently asked questions")
    show_faqs = models.BooleanField(default=True)
    cta_eyebrow = models.CharField(max_length=100, default="Let's build together")
    cta_heading = models.CharField(max_length=200, default="Ready to discuss your project?")
    cta_description = models.TextField(default="Tell us what you're planning. We'll help you map out the right solution for your business.")
    cta_button_text = models.CharField(max_length=80, default="Get a Quote")
    cta_button_url = models.CharField(max_length=500, default="/contact/", help_text="Internal path or full URL.")
    show_cta = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Service"
        verbose_name_plural = "Services"

    @property
    def features_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]

    @property
    def benefits_list(self):
        return [line.strip() for line in self.benefits.splitlines() if line.strip()]

    @property
    def process_steps_list(self):
        return [line.strip() for line in self.process_steps.splitlines() if line.strip()]

    @property
    def technologies_list(self):
        return [item.strip() for item in self.technologies.replace("\
", ",").split(",") if item.strip()]

    @property
    def faq_items(self):
        items = []
        for line in self.faqs.splitlines():
            if "|" in line:
                question, answer = line.split("|", 1)
                if question.strip() and answer.strip():
                    items.append({"question": question.strip(), "answer": answer.strip()})
        return items

    @property
    def features_list(self):
        return [line.strip() for line in self.features.splitlines() if line.strip()]

    @property
    def benefits_list(self):
        return [line.strip() for line in self.benefits.splitlines() if line.strip()]

    @property
    def process_steps_list(self):
        return [line.strip() for line in self.process_steps.splitlines() if line.strip()]

    @property
    def technologies_list(self):
        return [item.strip() for item in self.technologies.split(",") if item.strip()]

    @property
    def faq_items(self):
        items = []
        for line in self.faqs.splitlines():
            if "|" in line:
                question, answer = line.split("|", 1)
                if question.strip() and answer.strip():
                    items.append({"question": question.strip(), "answer": answer.strip()})
        return items

    def __str__(self):
        return self.title


class ProjectCategory(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Project Category"
        verbose_name_plural = "Project Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Project(models.Model):
    category = models.ForeignKey(
        ProjectCategory,
        on_delete=models.SET_NULL,
        related_name="projects",
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=200)
    client_name = models.CharField(max_length=200)
    description = models.TextField()
    image = models.ImageField(upload_to="projects/", blank=True, null=True)
    technologies = models.CharField(
        max_length=500, help_text="Comma-separated technologies"
    )
    live_url = models.URLField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Project"
        verbose_name_plural = "Projects"

    @property
    def technologies_list(self):
        return [item.strip() for item in self.technologies.split(",") if item.strip()]

    def __str__(self):
        return self.title


class Testimonial(models.Model):
    name = models.CharField(max_length=200)
    position = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True)
    photo = models.ImageField(upload_to="testimonials/", blank=True, null=True)
    message = models.TextField()
    rating = models.PositiveIntegerField(
        default=5, choices=[(i, i) for i in range(1, 6)]
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Testimonial"
        verbose_name_plural = "Testimonials"

    def __str__(self):
        return f"{self.name} - {self.company}"


class PricingPlan(models.Model):
    name = models.CharField(max_length=100)
    price = models.CharField(max_length=50)
    description = models.CharField(max_length=200)
    features = models.TextField(help_text="One feature per line")
    is_featured = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "-created_at"]
        verbose_name = "Pricing Plan"
        verbose_name_plural = "Pricing Plans"

    def get_features_list(self):
        return [item.strip() for item in self.features.splitlines() if item.strip()]

    def __str__(self):
        return self.name


class ContactMessage(models.Model):
    ENQUIRY_STATUS_CHOICES = [
        ("new", "New"),
        ("read", "Read"),
        ("in_progress", "In Progress"),
        ("replied", "Replied"),
        ("closed", "Closed"),
    ]
    EMAIL_STATUS_CHOICES = [
        ("pending", "Pending"),
        ("sending", "Sending"),
        ("sent", "Sent"),
        ("failed", "Failed"),
    ]
    REPLY_METHOD_CHOICES = [
        ("email", "Email"),
        ("phone", "Phone"),
        ("whatsapp", "WhatsApp"),
    ]

    name = models.CharField(max_length=200)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    subject = models.CharField(max_length=300, blank=True)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=ENQUIRY_STATUS_CHOICES, default="new", db_index=True)
    read_at = models.DateTimeField(blank=True, null=True)
    read_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, related_name="read_contact_messages")
    email_status = models.CharField(max_length=12, choices=EMAIL_STATUS_CHOICES, default="pending", db_index=True)
    email_error = models.TextField(blank=True)
    email_attempts = models.PositiveIntegerField(default=0)
    last_email_attempt_at = models.DateTimeField(blank=True, null=True)
    email_sent_at = models.DateTimeField(blank=True, null=True)
    reply_method = models.CharField(max_length=12, choices=REPLY_METHOD_CHOICES, blank=True)
    reply_message = models.TextField(blank=True)
    reply_notes = models.TextField(blank=True)
    replied_at = models.DateTimeField(blank=True, null=True)
    replied_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, related_name="replied_contact_messages")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Contact Message"
        verbose_name_plural = "Contact Messages"

    def __str__(self):
        return f"{self.name} - {self.email}"


class TeamMember(models.Model):
    name = models.CharField(max_length=200)
    role = models.CharField(max_length=200)
    photo = models.ImageField(upload_to="team/", blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    show_on_dashboard = models.BooleanField(
        "Show in dashboard leadership",
        default=False,
        help_text="Enable this only for people you want to feature in the dashboard leadership section. The role/title is displayed exactly as entered above.",
    )

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Team Member"
        verbose_name_plural = "Team Members"

    def __str__(self):
        return f"{self.name} - {self.role}"


class CompanyHighlight(models.Model):
    title = models.CharField(max_length=150)
    description = models.CharField(max_length=250)
    icon = models.CharField(
        max_length=100, blank=True, help_text="Optional icon class (e.g., 'fas fa-rocket')"
    )
    image = models.ImageField(upload_to="company-highlights/", blank=True, null=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "title"]
        verbose_name = "Company Highlight"
        verbose_name_plural = "Company Highlights"

    def __str__(self):
        return self.title


def validate_legal_banner_size(image):
    if image.size > 5 * 1024 * 1024:
        raise ValidationError("Legal page banner image must be 5 MB or smaller.")


class LegalPage(models.Model):
    PAGE_TYPES = [
        ("privacy-policy", "Privacy Policy"),
        ("terms-and-conditions", "Terms & Conditions"),
        ("cookie-policy", "Cookie Policy"),
        ("disclaimer", "Disclaimer"),
        ("refund-cancellation-policy", "Refund & Cancellation Policy"),
    ]

    page_type = models.SlugField(max_length=80, unique=True, choices=PAGE_TYPES)
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=180, unique=True)
    summary = models.CharField(max_length=300, blank=True)
    banner_image = models.ImageField(
        upload_to="legal-pages/",
        blank=True,
        null=True,
        validators=[
            FileExtensionValidator(["jpg", "jpeg", "png", "webp"]),
            validate_legal_banner_size,
        ],
        help_text="Optional wide banner image (JPG, PNG or WebP; maximum 5 MB).",
    )
    banner_image_alt = models.CharField(
        max_length=180,
        blank=True,
        help_text="Describe the banner image for accessibility. Leave blank if decorative.",
    )
    content = models.TextField(
        blank=True,
        help_text="Use the rich text editor for headings, paragraphs, lists, links and quotations.",
    )
    seo_title = models.CharField(max_length=220, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    effective_date = models.DateField(blank=True, null=True)
    is_published = models.BooleanField(
        default=False,
        help_text="Only published pages are accessible to public visitors.",
    )
    show_in_footer = models.BooleanField(
        default=False,
        help_text="Show this published page in the website footer.",
    )
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["display_order", "title"]
        verbose_name = "Legal Page"
        verbose_name_plural = "Legal Pages"

    def save(self, *args, **kwargs):
        allowed_tags = [
            "p", "br", "h2", "h3", "h4", "strong", "b", "em", "i",
            "u", "ul", "ol", "li", "a", "blockquote", "hr",
        ]
        allowed_attributes = {
            "a": ["href", "title"],
        }
        self.content = bleach.clean(
            self.content or "",
            tags=allowed_tags,
            attributes=allowed_attributes,
            protocols=["http", "https", "mailto"],
            strip=True,
        )
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class SiteSettings(models.Model):
    key = models.CharField(max_length=100, unique=True)
    value = models.TextField()
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        verbose_name = "Legacy Site Setting"
        verbose_name_plural = "Legacy Site Settings"

    def __str__(self):
        return self.key


class SiteConfiguration(SingletonModel):
    site_name = models.CharField(max_length=100, default="TechNova")
    site_tagline = models.CharField(
        max_length=200, default="Digital Solutions for Modern Business"
    )
    logo = models.ImageField(upload_to="branding/", blank=True, null=True)
    meta_description = models.TextField(
        default=(
            "Building scalable digital solutions for modern businesses. "
            "Web development, mobile apps, AI solutions, and cloud services."
        )
    )
    meta_keywords = models.CharField(
        max_length=300,
        default=(
            "web development, mobile apps, AI solutions, cloud computing, "
            "UI UX design, startup, technology"
        ),
    )
    author_name = models.CharField(max_length=100, default="TechNova")
    navbar_cta_text = models.CharField(max_length=50, default="Get Started")
    footer_description = models.TextField(
        default=(
            "Building scalable digital solutions for modern businesses. "
            "We transform ideas into powerful technology that drives growth."
        )
    )
    contact_email = models.EmailField(default="hello@technova.com")
    contact_phone = models.CharField(max_length=50, default="+1 (555) 123-4567")
    contact_address = models.TextField(
        default="123 Tech Street, Suite 100, San Francisco, CA 94105"
    )
    working_hours = models.CharField(
        max_length=100, default="Mon - Fri: 9:00 AM - 6:00 PM"
    )
    map_embed_url = models.CharField(
        max_length=100,
        blank=True,
        help_text="Enter coordinates as 'latitude,longitude' e.g. '24.8607,67.0011'",
    )
    map_placeholder_text = models.CharField(
        max_length=150, default="Set map coordinates in admin panel."
    )
    footer_copyright = models.CharField(
        max_length=200, default="TechNova. All rights reserved."
    )
    privacy_policy_url = models.URLField(blank=True)
    terms_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    twitter_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)
    github_url = models.URLField(blank=True)

    class Meta:
        verbose_name = "Site Configuration"
        verbose_name_plural = "Site Configuration"

    def __str__(self):
        return "Site Configuration"


class HomePageContent(SingletonModel):
    why_title = models.CharField(max_length=120, default="Why Choose ARBEOX?")
    why_description = models.TextField(default="A technology partner focused on practical, reliable digital solutions.")
    why_image = models.ImageField(upload_to="homepage/", blank=True, null=True)
    why_is_visible = models.BooleanField(default=True)

    # Homepage section visibility controls (managed from Dashboard > Home Page Content).
    show_hero = models.BooleanField("Show hero section", default=True)
    hero_background_image = models.ImageField(
        "Hero background image",
        upload_to="homepage/hero/",
        blank=True,
        null=True,
        help_text="Upload the homepage hero background. Stored in Cloudinary when CLOUDINARY_URL is configured.",
    )
    show_services = models.BooleanField("Show services section", default=True)
    show_about = models.BooleanField("Show about section", default=True)
    show_portfolio = models.BooleanField("Show portfolio section", default=True)
    show_testimonials = models.BooleanField("Show testimonials section", default=True)
    show_pricing = models.BooleanField("Show pricing section", default=True)
    show_contact = models.BooleanField("Show contact section", default=True)
    show_latest_insights = models.BooleanField("Show latest insights section", default=True)
    insights_eyebrow = models.CharField(max_length=80, default="From our journal")
    insights_title = models.CharField(max_length=120, default="Latest Insights")
    insights_description = models.TextField(default="Ideas, updates and practical technology insights from ARBEOX.")
    insights_link_text = models.CharField(max_length=60, default="View all articles")
    insights_empty_text = models.CharField(max_length=180, default="New ARBEOX articles will appear here soon.")
    hero_badge = models.CharField(
        max_length=100, default="Transforming Ideas Into Reality"
    )
    hero_title_line_one = models.CharField(max_length=100, default="We Build Scalable")
    hero_title_line_two = models.CharField(max_length=100, default="Digital Solutions")
    hero_description = models.TextField(
        default=(
            "From web development to AI solutions, we help startups and "
            "enterprises transform their vision into powerful, scalable technology."
        )
    )
    hero_primary_cta_text = models.CharField(max_length=50, default="Get Started")
    hero_secondary_cta_text = models.CharField(max_length=50, default="View Our Work")
    hero_stat_1_value = models.CharField(max_length=50, default="500+")
    hero_stat_1_label = models.CharField(max_length=100, default="Projects Completed")
    hero_stat_2_value = models.CharField(max_length=50, default="150+")
    hero_stat_2_label = models.CharField(max_length=100, default="Happy Clients")
    hero_stat_3_value = models.CharField(max_length=50, default="8+")
    hero_stat_3_label = models.CharField(max_length=100, default="Years Experience")
    services_eyebrow = models.CharField(max_length=50, default="Our Services")
    services_title = models.CharField(
        max_length=120, default="Comprehensive Tech Solutions"
    )
    services_description = models.TextField(
        default=(
            "We offer end-to-end technology services tailored to your business "
            "needs, from concept to deployment and beyond."
        )
    )
    about_eyebrow = models.CharField(max_length=50, default="About Us")
    about_title = models.CharField(
        max_length=120, default="Driving Innovation Since 2018"
    )
    about_description_one = models.TextField(
        default=(
            "TechNova is a forward-thinking technology startup dedicated to helping "
            "businesses navigate the digital landscape."
        )
    )
    about_description_two = models.TextField(
        default=(
            "Our mission is to empower businesses with scalable, innovative "
            "technology solutions that transform their operations and accelerate growth."
        )
    )
    about_stat_1_value = models.CharField(max_length=50, default="500+")
    about_stat_1_label = models.CharField(max_length=100, default="Projects")
    about_stat_2_value = models.CharField(max_length=50, default="150+")
    about_stat_2_label = models.CharField(max_length=100, default="Clients")
    about_stat_3_value = models.CharField(max_length=50, default="8+")
    about_stat_3_label = models.CharField(max_length=100, default="Years")
    about_link_text = models.CharField(max_length=50, default="Learn More")
    mission_title = models.CharField(max_length=100, default="Our Mission")
    mission_text = models.TextField(
        default=(
            "To deliver innovative technology solutions that empower businesses "
            "to succeed in the digital age."
        )
    )
    vision_title = models.CharField(max_length=100, default="Our Vision")
    vision_text = models.TextField(
        default=(
            "To be the leading technology partner for businesses seeking digital transformation."
        )
    )
    metric_1_value = models.CharField(max_length=50, default="98%")
    metric_1_label = models.CharField(max_length=100, default="Client Satisfaction")
    metric_2_value = models.CharField(max_length=50, default="24/7")
    metric_2_label = models.CharField(max_length=100, default="Support Available")
    portfolio_eyebrow = models.CharField(max_length=50, default="Our Work")
    portfolio_title = models.CharField(max_length=120, default="Featured Projects")
    portfolio_description = models.TextField(
        default=(
            "A showcase of our recent work spanning web development, mobile apps, "
            "and innovative technology solutions."
        )
    )
    portfolio_button_text = models.CharField(max_length=50, default="View All Projects")
    testimonials_eyebrow = models.CharField(max_length=50, default="Testimonials")
    testimonials_title = models.CharField(
        max_length=120, default="What Our Clients Say"
    )
    testimonials_description = models.TextField(
        default=(
            "Do not just take our word for it. Here is what our clients have to say "
            "about working with us."
        )
    )
    pricing_eyebrow = models.CharField(max_length=50, default="Pricing")
    pricing_title = models.CharField(
        max_length=120, default="Simple, Transparent Pricing"
    )
    pricing_description = models.TextField(
        default=(
            "Choose the plan that fits your needs. All plans include dedicated support "
            "and flexible options."
        )
    )
    pricing_featured_badge_text = models.CharField(
        max_length=50, default="Most Popular"
    )
    contact_eyebrow = models.CharField(max_length=50, default="Contact Us")
    contact_title = models.CharField(
        max_length=120, default="Let Us Build Something Amazing"
    )
    contact_description = models.TextField(
        default=(
            "Have a project in mind? Send us a message and we will get back to you soon."
        )
    )
    contact_form_title = models.CharField(max_length=100, default="Send Us a Message")
    contact_info_title = models.CharField(max_length=100, default="Get In Touch")
    office_title = models.CharField(max_length=100, default="Our Office")

    class Meta:
        verbose_name = "Home Page Content"
        verbose_name_plural = "Home Page Content"

    def __str__(self):
        return "Home Page Content"


class ServicesPageContent(SingletonModel):
    hero_title = models.CharField(max_length=120, default="Our Services")
    hero_description = models.TextField(
        default="We deliver cutting-edge technology solutions tailored to your business needs."
    )
    cta_title = models.CharField(
        max_length=120, default="Ready to Transform Your Business?"
    )
    cta_description = models.TextField(
        default="Let us discuss your project and find the perfect solution for your needs."
    )
    cta_primary_text = models.CharField(max_length=50, default="Get Started")
    cta_secondary_text = models.CharField(max_length=50, default="View Our Work")

    class Meta:
        verbose_name = "Services Page Content"
        verbose_name_plural = "Services Page Content"

    def __str__(self):
        return "Services Page Content"


class AboutPageContent(SingletonModel):
    hero_title = models.CharField(max_length=120, default="About TechNova")
    hero_description = models.TextField(
        default="Empowering businesses with innovative technology solutions since 2020."
    )
    intro_title = models.CharField(
        max_length=150, default="Transforming Ideas Into Digital Reality"
    )
    intro_description_one = models.TextField(
        default=(
            "TechNova is a leading IT startup dedicated to delivering cutting-edge "
            "digital solutions."
        )
    )
    intro_description_two = models.TextField(
        default=(
            "Our team of expert developers and designers works collaboratively to "
            "transform ideas into powerful, scalable, and user-friendly applications."
        )
    )
    stat_1_value = models.CharField(max_length=50, default="500+")
    stat_1_label = models.CharField(max_length=100, default="Projects Completed")
    stat_2_value = models.CharField(max_length=50, default="150+")
    stat_2_label = models.CharField(max_length=100, default="Happy Clients")
    mission_title = models.CharField(max_length=100, default="Our Mission")
    mission_text = models.TextField(
        default=(
            "To empower businesses with innovative technology solutions that drive "
            "growth, efficiency, and competitive advantage."
        )
    )
    vision_title = models.CharField(max_length=100, default="Our Vision")
    vision_text = models.TextField(
        default=(
            "To be the most trusted technology partner for businesses seeking "
            "digital transformation."
        )
    )
    show_team = models.BooleanField(default=True, help_text="Show or hide the Team Members section on the public About page and dashboard founder overview.")
    team_title = models.CharField(max_length=100, default="Meet Our Team")
    team_description = models.TextField(
        default="Our talented team of experts is passionate about creating innovative solutions."
    )
    cta_title = models.CharField(max_length=120, default="Want to Work With Us?")
    cta_description = models.TextField(
        default="We are always ready to discuss exciting ideas and ambitious projects."
    )
    cta_button_text = models.CharField(max_length=50, default="Get in Touch")

    class Meta:
        verbose_name = "About Page Content"
        verbose_name_plural = "About Page Content"

    def __str__(self):
        return "About Page Content"


class PortfolioPageContent(SingletonModel):
    hero_title = models.CharField(max_length=120, default="Our Portfolio")
    hero_description = models.TextField(
        default="Showcasing our latest projects and success stories."
    )
    filter_all_label = models.CharField(max_length=50, default="All")
    cta_title = models.CharField(max_length=120, default="Have a Project in Mind?")
    cta_description = models.TextField(
        default="Let us create something amazing together."
    )
    cta_primary_text = models.CharField(max_length=50, default="Start a Project")
    cta_secondary_text = models.CharField(max_length=50, default="Contact Us")

    class Meta:
        verbose_name = "Portfolio Page Content"
        verbose_name_plural = "Portfolio Page Content"

    def __str__(self):
        return "Portfolio Page Content"


class PortfolioProfile(SingletonModel):
    is_visible = models.BooleanField(default=False)
    section_badge = models.CharField(max_length=50, default="Personal Profile")
    name = models.CharField(max_length=120, blank=True)
    role = models.CharField(max_length=150, blank=True)
    photo = models.ImageField(upload_to="portfolio/profile/", blank=True, null=True)
    introduction = models.TextField(
        blank=True,
        help_text="Short intro shown near your portfolio profile.",
    )
    experience_summary = models.TextField(
        blank=True,
        help_text="Write about your experience, strengths, and work style.",
    )
    years_experience = models.PositiveIntegerField(default=0)
    projects_completed = models.PositiveIntegerField(default=0)
    happy_clients = models.PositiveIntegerField(default=0)
    location = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=50, blank=True)
    skills = models.CharField(
        max_length=300,
        blank=True,
        help_text="Comma-separated skills or specialties.",
    )
    primary_button_text = models.CharField(max_length=50, default="Contact Me")
    secondary_button_text = models.CharField(max_length=50, default="View Services")

    class Meta:
        verbose_name = "Portfolio Profile"
        verbose_name_plural = "Portfolio Profile"

    @property
    def skills_list(self):
        return [item.strip() for item in self.skills.split(",") if item.strip()]

    def __str__(self):
        return "Portfolio Profile"


class ContactPageContent(SingletonModel):
    hero_title = models.CharField(max_length=120, default="Contact Us")
    hero_description = models.TextField(
        default="Get in touch with us for your next project."
    )
    form_title = models.CharField(max_length=100, default="Send Us a Message")
    info_title = models.CharField(max_length=100, default="Contact Information")
    social_title = models.CharField(max_length=100, default="Follow Us")
    map_title = models.CharField(max_length=100, default="Find Us on Map")
    submit_button_text = models.CharField(max_length=50, default="Send Message")
    success_message = models.CharField(
        max_length=200,
        default="Thank you for your message! We will get back to you soon.",
    )

    class Meta:
        verbose_name = "Contact Page Content"
        verbose_name_plural = "Contact Page Content"

    def __str__(self):
        return "Contact Page Content"


class ContactFormValidationSettings(SingletonModel):
    """Dashboard-managed rules for the public contact enquiry form."""
    name_required = models.BooleanField(default=True)
    name_min_length = models.PositiveSmallIntegerField(default=2)
    name_max_length = models.PositiveSmallIntegerField(default=200)
    email_required = models.BooleanField(default=True)
    phone_required = models.BooleanField(default=False)
    subject_required = models.BooleanField(default=False)
    subject_max_length = models.PositiveSmallIntegerField(default=300)
    message_required = models.BooleanField(default=True)
    message_min_length = models.PositiveSmallIntegerField(default=10)
    message_max_length = models.PositiveIntegerField(default=10000)

    class Meta:
        verbose_name = "Contact Form Validation Settings"
        verbose_name_plural = "Contact Form Validation Settings"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.name_min_length < 2 or self.name_max_length < self.name_min_length or self.name_max_length > 200:
            raise ValidationError("Name length must be between 2 and 200 characters.")
        if self.message_min_length < 1 or self.message_max_length < self.message_min_length or self.message_max_length > 10000:
            raise ValidationError("Message length must be consistent and cannot exceed 10,000 characters.")
        if self.subject_max_length < 1 or self.subject_max_length > 300:
            raise ValidationError("Subject maximum length must be between 1 and 300 characters.")

    def __str__(self):
        return "Contact Form Validation Settings"


class BlogPageContent(SingletonModel):
    is_visible = models.BooleanField(
        "Show Insights page",
        default=True,
        help_text="Turn off to hide the Insights page from visitors and navigation.",
    )
    hero_badge = models.CharField(max_length=100, default="ARBEOX Insights")
    hero_title = models.CharField(max_length=160, default="Ideas, technology & perspectives")
    hero_description = models.TextField(default="Explore our latest articles, guides and company updates.")
    empty_title = models.CharField(max_length=120, default="Insights are coming soon")
    empty_description = models.CharField(max_length=180, default="Please check back for our latest updates.")
    read_article_text = models.CharField(max_length=60, default="Read article")

    class Meta:
        verbose_name = "Blog Page Content"
        verbose_name_plural = "Blog Page Content"

    def __str__(self):
        return "Blog Page Content"


class CareerPageContent(SingletonModel):
    hero_badge = models.CharField(max_length=100, default="Careers at ARBEOX")
    hero_title = models.CharField(max_length=160, default="Build what's next with us")
    hero_description = models.TextField(default="Explore opportunities to learn, create and grow with our team.")
    empty_title = models.CharField(max_length=140, default="No open positions right now")
    empty_description = models.TextField(default="You can still send us your profile for future opportunities.")
    apply_button_text = models.CharField(max_length=60, default="Apply for this role")
    application_intro_title = models.CharField(max_length=120, default="Interested in joining our team?")
    application_intro_description = models.TextField(default="Send us your profile and we'll keep you in mind for future opportunities.")
    application_title = models.CharField(max_length=120, default="Submit your application")
    application_description = models.CharField(max_length=200, default="Upload your resume (PDF, DOC or DOCX, up to 5 MB).")
    submit_button_text = models.CharField(max_length=60, default="Submit application")
    success_message = models.CharField(max_length=200, default="Your application has been submitted successfully.")
    required_error = models.CharField(max_length=200, default="Name, email and resume are required.")
    resume_error = models.CharField(max_length=220, default="Resume must be PDF, DOC or DOCX and no larger than 5 MB.")

    class Meta:
        verbose_name = "Career Page Content"
        verbose_name_plural = "Career Page Content"

    def __str__(self):
        return "Career Page Content"


class BlogPost(models.Model):
    STATUS_CHOICES = [("draft", "Draft"), ("published", "Published")]
    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=240, unique=True, blank=True)
    excerpt = models.TextField(blank=True)
    content = models.TextField(help_text="Blog article content; plain text and line breaks are supported.")
    featured_image = models.ImageField(upload_to="blogs/", blank=True, null=True)
    author = models.CharField(max_length=120, default="ARBEOX")
    category = models.CharField(max_length=100, blank=True)
    tags = models.CharField(max_length=300, blank=True, help_text="Comma-separated tags")
    seo_title = models.CharField(max_length=220, blank=True)
    seo_description = models.CharField(max_length=300, blank=True)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="draft")
    is_featured = models.BooleanField(default=False)
    published_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        if self.status == "published" and not self.published_at:
            from django.utils import timezone
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class CareerOpening(models.Model):
    EMPLOYMENT_CHOICES = [("Full-time", "Full-time"), ("Part-time", "Part-time"), ("Internship", "Internship"), ("Contract", "Contract")]
    title = models.CharField(max_length=180)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    department = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, default="Remote / India")
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_CHOICES, default="Full-time")
    experience = models.CharField(max_length=100, blank=True)
    salary_range = models.CharField(max_length=100, blank=True)
    description = models.TextField()
    requirements = models.TextField(blank=True, help_text="One requirement per line")
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    closing_date = models.DateField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-is_featured", "-created_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class CareerApplication(models.Model):
    opening = models.ForeignKey(CareerOpening, on_delete=models.SET_NULL, related_name="applications", blank=True, null=True)
    full_name = models.CharField(max_length=160)
    email = models.EmailField()
    phone = models.CharField(max_length=30, blank=True)
    cover_letter = models.TextField(blank=True)
    resume = models.FileField(upload_to="career-resumes/")
    is_reviewed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.full_name} - {self.opening or 'General application'}"

class DashboardUserProfile(models.Model):
    """Stores validated contact details and least-privilege role for dashboard staff."""
    ROLE_CONTENT = "content_manager"
    ROLE_HR = "hr_manager"
    ROLE_ENQUIRY = "enquiry_manager"
    ROLE_VIEWER = "viewer"
    ROLE_CHOICES = [
        (ROLE_CONTENT, "Content Manager"),
        (ROLE_HR, "HR Manager"),
        (ROLE_ENQUIRY, "Enquiry Manager"),
        (ROLE_VIEWER, "Viewer (read only)"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="dashboard_profile",
    )
    phone = models.CharField(max_length=20, unique=True)
    email_verified = models.BooleanField(default=False)
    role = models.CharField(max_length=24, choices=ROLE_CHOICES, default=ROLE_VIEWER)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Dashboard profile: {self.user}"
