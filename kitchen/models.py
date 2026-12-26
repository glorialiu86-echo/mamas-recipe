from django.contrib.auth.models import User
from django.db import models
from django.urls import reverse


class Family(models.Model):
    muted_ingredients = models.JSONField(default=list, blank=True)
    # Older albums stay unset until their manager supplies the public location.
    home_country = models.CharField(max_length=2, blank=True)
    home_region = models.CharField(max_length=12, blank=True)
    has_published = models.BooleanField(default=False, editable=False)
    manager = models.OneToOneField(User, on_delete=models.PROTECT)
    name = models.CharField(max_length=60)
    blocked = models.ManyToManyField(
        "self", symmetrical=False, related_name="blocked_by", blank=True
    )

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("family", args=[self.pk])


class Book(models.Model):
    class Alignment(models.TextChoices):
        GOOD = "good", "Good"
        EVIL = "evil", "Evil"
        NEUTRAL = "neutral", "Neutral"

    alignment = models.CharField(max_length=7, choices=Alignment.choices, default=Alignment.GOOD)
    agreements = models.ManyToManyField(Family, blank=True, related_name="agreed_recipes")
    family = models.ForeignKey(Family, on_delete=models.PROTECT, related_name="books")
    parent = models.ForeignKey(
        "Page", null=True, blank=True, on_delete=models.PROTECT, related_name="branches"
    )
    public = models.BooleanField(default=False)
    hidden = models.BooleanField(default=False)
    stars = models.ManyToManyField(Family, blank=True, related_name="stars")
    proposal = models.ForeignKey(
        "Page", null=True, editable=False, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        indexes = [
            models.Index(fields=["public", "hidden", "front_shows", "id"], name="front_candidates"),
            models.Index(fields=["public", "hidden", "id"], name="public_books"),
        ]

    front_shows = models.PositiveBigIntegerField(default=0, editable=False)

    def get_absolute_url(self):
        return reverse("book", args=[self.pk])

    @property
    def latest(self):
        return self.pages.last()


class Portrait(models.Model):
    upload_id = models.UUIDField(null=True, unique=True, editable=False)
    key = models.CharField(max_length=32, unique=True, null=True)
    family = models.ForeignKey(Family, null=True, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True, null=True)
    byte_size = models.PositiveIntegerField(default=0)
    sizes = models.JSONField(default=dict)
    state = models.CharField(max_length=12, default="claimed")
    checksum = models.CharField(max_length=64, blank=True, db_index=True)
    flagged = models.BooleanField(default=False)


class SupportOrigin(models.Model):
    """Public country snapshot for a current like. Not an identity or a home address."""

    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    family = models.ForeignKey(Family, on_delete=models.CASCADE)
    country = models.CharField(max_length=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["book", "family"], name="one_origin_per_like")
        ]


class Page(models.Model):
    submission = models.UUIDField(null=True, unique=True, editable=False)
    submitted_values = models.CharField(max_length=64, blank=True, editable=False)
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="pages")
    number = models.PositiveIntegerField()
    created = models.DateTimeField(auto_now_add=True)
    doc = models.JSONField()
    approved = models.BooleanField(default=False)
    portrait = models.ForeignKey(Portrait, null=True, blank=True, on_delete=models.PROTECT)

    @property
    def photo(self):
        return self.portrait_id is not None

    warm = models.BooleanField(default=True)
    translations = models.JSONField(default=dict, blank=True)
    credits = models.JSONField(default=list, blank=True)
    merged = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT)

    class Meta:
        unique_together = [("book", "number")]

    def get_absolute_url(self):
        return reverse("page", args=[self.book_id, self.number])


class Note(models.Model):
    thanked_at = models.DateTimeField(null=True, blank=True, editable=False)

    def get_absolute_url(self):
        return reverse("recreation", args=[self.pk])

    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="notes")
    family = models.ForeignKey(Family, on_delete=models.PROTECT)
    kind = models.CharField(max_length=15)
    practice = models.JSONField(default=dict, blank=True)
    share_origin = models.BooleanField(default=False)
    country = models.CharField(max_length=2, blank=True)
    region = models.CharField(max_length=80, blank=True)
    city = models.CharField(max_length=60, blank=True)
    changes = models.TextField(blank=True)
    result = models.TextField()
    picture = models.ForeignKey(Portrait, null=True, blank=True, on_delete=models.PROTECT)
    hidden = models.BooleanField(default=False)
    created = models.DateTimeField(auto_now_add=True)


class Steward(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    language = models.CharField(max_length=12)
    expires = models.DateTimeField()

    class Meta:
        unique_together = (("user", "language"),)


class Report(models.Model):
    # Old records remain operator-only. A case points to one submitted item.
    kind = models.CharField(max_length=12, default="legacy")
    target = models.PositiveBigIntegerField(default=0)
    owner = models.ForeignKey(Family, on_delete=models.CASCADE, null=True)
    language = models.CharField(max_length=12, blank=True)
    state = models.CharField(max_length=16, default="reported", db_index=True)
    fingerprint = models.CharField(max_length=64, blank=True)
    appeal = models.TextField(blank=True)
    decision = models.CharField(max_length=300, blank=True)
    history = models.JSONField(default=list)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [models.Index(fields=["kind", "target", "state"], name="case_target")]

    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    # Only a maintained decision on an exact base image, never a general report.
    prohibited_digest = models.CharField(max_length=64, blank=True, db_index=True)
    reason = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)


class Correspondence(models.Model):
    """One consent decision per unordered pair, across every book and version."""

    requester = models.ForeignKey(Family, on_delete=models.CASCADE, related_name="outgoing")
    recipient = models.ForeignKey(Family, on_delete=models.CASCADE, related_name="incoming")
    page = models.ForeignKey(Page, on_delete=models.PROTECT)
    reason = models.CharField(max_length=16)
    state = models.CharField(max_length=10, default="pending")
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(requester=models.F("recipient")), name="distinct_households"
            ),
            models.UniqueConstraint(
                models.functions.Least("requester", "recipient"),
                models.functions.Greatest("requester", "recipient"),
                name="one_correspondence_per_pair",
            ),
        ]

    def get_absolute_url(self):
        return reverse("correspondence", args=[self.pk])

    @property
    def source_visible(self):
        return self.page.approved and self.page.book.public and not self.page.book.hidden


class PrivateLetter(models.Model):
    thread = models.ForeignKey(Correspondence, on_delete=models.CASCADE, related_name="letters")
    sender = models.ForeignKey(Family, on_delete=models.PROTECT)
    body = models.TextField(max_length=4000)
    created = models.DateTimeField(auto_now_add=True)
    opened = models.BooleanField(default=False)


class LetterReport(models.Model):
    letter = models.OneToOneField(PrivateLetter, on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)


class Memory(models.Model):
    """One visibility decision per item, shared across revisions of this dish."""

    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name="memories")
    # A step belongs to one exact recipe revision. Its photo retains normal album controls.
    step_page = models.ForeignKey(Page, null=True, on_delete=models.SET_NULL, related_name="step_photos")
    step_number = models.PositiveSmallIntegerField(null=True)
    kind = models.CharField(max_length=20)
    text = models.TextField(blank=True)
    portrait = models.OneToOneField(Portrait, null=True, blank=True, on_delete=models.PROTECT)
    translations = models.JSONField(default=dict,blank=True)
    public = models.BooleanField(default=False)
    revision = models.PositiveIntegerField(default=1)

    def get_absolute_url(self):
        return reverse("memory", args=[self.pk])


class Tribute(models.Model):
    """An opt-in view of one signed-off recipe version, never a copy of its words."""

    page = models.OneToOneField(Page, on_delete=models.CASCADE)
    relation = models.CharField(max_length=20)
    custom = models.CharField(max_length=32, blank=True)
    labels = models.JSONField(default=dict, blank=True)
    photo = models.ForeignKey(Memory, null=True, on_delete=models.SET_NULL)
    revision = models.PositiveIntegerField(default=0)
    enabled = models.BooleanField(default=False)

    def get_absolute_url(self):
        return self.page.get_absolute_url() + "thanks/"

    @property
    def shared_photo(self):
        item = self.photo
        if (
            item
            and item.book_id == self.page.book_id
            and item.public
            and item.portrait_id
            and item.revision == self.revision
        ):
            return item


class SearchTag(models.Model):
    """One normalized public value per field and revision, independent of private data."""

    page = models.ForeignKey(Page, on_delete=models.CASCADE, related_name="search_tags")
    kind = models.CharField(max_length=12)
    value = models.TextField()
    tokens = models.TextField()

    class Meta:
        indexes = [models.Index(fields=["kind", "value", "page"], name="catalog_value")]


class CoverTranslation(models.Model):
    # Content identity is shared by identical versions, not by mutable book id.
    fingerprint = models.CharField(max_length=64, primary_key=True)
    page = models.ForeignKey(Page, on_delete=models.SET_NULL, null=True)
    target = models.CharField(max_length=3)
    ready = models.JSONField(default=dict)
    due = models.DateTimeField(db_index=True, null=True)


class CoverUsage(models.Model):
    started = models.DateTimeField(auto_now_add=True, db_index=True)
    model = models.CharField(max_length=40)
    target = models.CharField(max_length=3)
    status = models.CharField(max_length=20, default="reserved")
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)
    micro_yuan = models.PositiveIntegerField()


class Confirmation(models.Model):
    family = models.ForeignKey(Family, on_delete=models.CASCADE)
    purpose = models.CharField(max_length=32)
    subject = models.PositiveBigIntegerField()
    version = models.CharField(max_length=32)
    recorded_at = models.DateTimeField(auto_now_add=True)

    @classmethod
    def record(cls, family, purpose, subject):
        return cls.objects.create(
            family=family, purpose=purpose, subject=subject.pk, version=TERMS_VERSION
        )


TERMS_VERSION = "2026-12-25.2"
