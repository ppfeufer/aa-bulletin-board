"""
The views
"""

__lazy_modules__ = ["django.core.handlers.wsgi", "django.http"]


# Standard Library
from typing import TYPE_CHECKING

# Django
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import Prefetch
from django.shortcuts import redirect, render
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

# Alliance Auth
from allianceauth.groupmanagement.models import Group
from allianceauth.services.hooks import get_extension_logger

# AA Bulletin Board
from aa_bulletin_board.forms import Bulletin, BulletinForm
from aa_bulletin_board.providers.applogger import AppLogger

logger = AppLogger(my_logger=get_extension_logger(name=__name__))

if TYPE_CHECKING:
    # Django
    from django.core.handlers.wsgi import WSGIRequest
    from django.http import HttpResponse, HttpResponseRedirect


@login_required
@permission_required(
    perm="aa_bulletin_board.basic_access",
    raise_exception=True,
)
def dashboard(request: "WSGIRequest") -> "HttpResponse":
    """
    Index view

    :param request:
    :type request:
    :return:
    :rtype:
    """

    logger.debug("Dashboard opened by user: %s", request.user)

    bulletins = (
        Bulletin.objects.prefetch_related(
            Prefetch(lookup="groups", queryset=Group.objects.order_by("name"))
        )
        .user_has_access(user=request.user)
        .order_by("-created_date")
    )

    context = {"bulletins": bulletins}

    return render(
        request=request,
        template_name="aa_bulletin_board/dashboard.html",
        context=context,
    )


@login_required
@permission_required(
    perm="aa_bulletin_board.manage_bulletins",
    raise_exception=True,
)
def create_bulletin(request: "WSGIRequest") -> "HttpResponse":
    """
    Edit an existing bulletin

    :param request:
    :type request:
    :return:
    :rtype:
    """

    # Create an empty form
    form = BulletinForm()

    # If we have a POST request
    if request.method == "POST":
        # Create a form instance from the POST request and populate it with data
        form = BulletinForm(data=request.POST)

        # Check whether it's valid
        if form.is_valid():
            bulletin__title = form.cleaned_data["title"]
            bulletin__content = form.cleaned_data["content"]
            bulletin__created_date = timezone.now()

            # Save the new bulletin
            bulletin = Bulletin(
                title=bulletin__title,
                content=bulletin__content,
                created_date=bulletin__created_date,
                created_by=request.user,
            )
            bulletin.save()

            bulletin.groups.set(  # pylint: disable=no-member
                form.cleaned_data["groups"]
            )

            messages.success(
                request=request,
                message=_('Bulletin "{bulletin_title}" created.').format(
                    bulletin_title=bulletin__title
                ),
            )

            logger.debug(
                'Bulletin "%s" created by user: %s',
                bulletin__title,
                request.user,
            )

            return redirect(to="aa_bulletin_board:view_bulletin", slug=bulletin.slug)

    context = {"form": form, "bulletin": False}

    return render(
        request=request,
        template_name="aa_bulletin_board/edit-bulletin.html",
        context=context,
    )


@login_required
@permission_required(
    perm="aa_bulletin_board.basic_access",
    raise_exception=True,
)
def view_bulletin(request: "WSGIRequest", slug: str) -> "HttpResponse":
    """
    View a bulletin

    :param request:
    :type request:
    :param slug:
    :type slug:
    :return:
    :rtype:
    """

    logger.debug(
        "User %s is trying to view bulletin with slug: %s",
        request.user,
        slug,
    )

    try:
        bulletin: Bulletin = Bulletin.objects.user_has_access(user=request.user).get(
            slug=slug
        )
        context = {"bulletin": bulletin, "slug": slug}

        return render(
            request=request,
            template_name="aa_bulletin_board/bulletin.html",
            context=context,
        )
    except Bulletin.DoesNotExist:
        messages.warning(
            request=request,
            message=_(
                "The bulletin you are looking for does either not exist, or you don't "
                "have access to it."
            ),
        )

        return redirect(to="aa_bulletin_board:dashboard")


@login_required
@permission_required(
    perm="aa_bulletin_board.manage_bulletins",
    raise_exception=True,
)
def edit_bulletin(request: "WSGIRequest", slug: str) -> "HttpResponse":
    """
    Edit an existing bulletin

    :param request:
    :type request:
    :param slug:
    :type slug:
    :return:
    :rtype:
    """

    try:
        bulletin: Bulletin = Bulletin.objects.get(slug=slug)

        logger.debug(
            "User %s is trying to edit bulletin: %s",
            request.user,
            bulletin.title,
        )
    except Bulletin.DoesNotExist:
        messages.warning(
            request=request,
            message=_("The bulletin you are trying to edit does not exist."),
        )

        return redirect(to="aa_bulletin_board:dashboard")

    # Create the form instance
    form = BulletinForm(instance=bulletin)

    # If we have a POST request
    if request.method == "POST":
        # Create the form instance and populate it with the data from te POST request
        form = BulletinForm(data=request.POST, instance=bulletin)

        # Check whether it's valid
        if form.is_valid():
            bulletin__title = form.cleaned_data["title"]
            bulletin__content = form.cleaned_data["content"]
            bulletin__updated_date = timezone.now()

            # Save the updated bulletin
            bulletin.title = bulletin__title
            bulletin.content = bulletin__content
            bulletin.updated_date = bulletin__updated_date
            bulletin.groups.set(form.cleaned_data["groups"])
            bulletin.save()

            messages.success(
                request=request,
                message=_('Bulletin "{bulletin_title}" updated.').format(
                    bulletin_title=bulletin__title
                ),
            )

            logger.debug(
                "User %s has updated bulletin: %s",
                request.user,
                bulletin__title,
            )

            return redirect(to="aa_bulletin_board:view_bulletin", slug=bulletin.slug)

    context = {"form": form, "existing_bulletin": True, "bulletin": bulletin}

    return render(
        request=request,
        template_name="aa_bulletin_board/edit-bulletin.html",
        context=context,
    )


@login_required
@permission_required(
    perm="aa_bulletin_board.manage_bulletins",
    raise_exception=True,
)
def remove_bulletin(request: "WSGIRequest", slug: str) -> "HttpResponseRedirect":
    """
    Remove bulletin

    :param request:
    :type request:
    :param slug:
    :type slug:
    :return:
    :rtype:
    """

    try:
        bulletin: Bulletin = Bulletin.objects.get(slug=slug)

        messages.success(
            request=request,
            message=_('Bulletin "{bulletin_title}" deleted.').format(
                bulletin_title=bulletin.title
            ),
        )

        bulletin.delete()

        logger.debug(
            'Bulletin "%s" deleted by user %s.',
            bulletin.title,
            request.user,
        )
    except Bulletin.DoesNotExist:
        messages.warning(
            request=request,
            message=_("The bulletin you are trying to delete does not exist."),
        )

    return redirect(to="aa_bulletin_board:dashboard")
