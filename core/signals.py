from django.db.models.signals import post_delete, pre_save
from django.dispatch import receiver

from core.images import delete_private_image, delete_public_image
from core.models import Offer, ProjectImage, QuotePhoto, SiteSettings


def _delete_if_replaced(sender, instance, field):
    if not instance.pk:
        return
    old = sender.objects.filter(pk=instance.pk).only(field).first()
    if not old:
        return
    old_file = getattr(old, field)
    new_file = getattr(instance, field)
    old_name = getattr(old_file, "name", "")
    new_name = getattr(new_file, "name", "")
    if old_name and old_name != new_name:
        delete_public_image(old_name)


@receiver(pre_save, sender=SiteSettings)
def site_settings_image_replaced(sender, instance, **kwargs):
    _delete_if_replaced(sender, instance, "hero_image")


@receiver(pre_save, sender=Offer)
def offer_image_replaced(sender, instance, **kwargs):
    _delete_if_replaced(sender, instance, "image")


@receiver(pre_save, sender=ProjectImage)
def project_image_replaced(sender, instance, **kwargs):
    _delete_if_replaced(sender, instance, "image")


@receiver(post_delete, sender=Offer)
def offer_image_deleted(sender, instance, **kwargs):
    if instance.image:
        delete_public_image(instance.image.name)


@receiver(post_delete, sender=ProjectImage)
def project_image_deleted(sender, instance, **kwargs):
    if instance.image:
        delete_public_image(instance.image.name)


@receiver(post_delete, sender=SiteSettings)
def site_settings_image_deleted(sender, instance, **kwargs):
    if instance.hero_image:
        delete_public_image(instance.hero_image.name)


@receiver(post_delete, sender=QuotePhoto)
def quote_photo_deleted(sender, instance, **kwargs):
    delete_private_image(instance.image.name)
    delete_private_image(instance.thumb)
