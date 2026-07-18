"""engine/cmds_forms.py — forms command group (Form Management)

Form backend functionality: contact forms, inquiry forms, subscription forms management and submission
"""

from __future__ import annotations

import click

from .cmds_base import emit, make_group, require_site
from .forms.form_engine import FormEngine


def register(cli, Ctx, pass_ctx):
    group = make_group(cli, "forms", "Form Management")

    @group.command(name="create", help="Create form")
    @click.option("--type", "form_type", required=True, type=click.Choice(["contact", "inquiry", "subscribe", "feedback"]))
    @click.option("--name", required=True)
    @click.pass_obj
    def create(ctx, form_type, name):
        require_site(ctx)
        fe = FormEngine(ctx.site)

        fields = []
        if form_type == "contact":
            fields = [
                {"name": "name", "type": "text", "label": "Name", "required": True},
                {"name": "email", "type": "email", "label": "Email", "required": True},
                {"name": "phone", "type": "tel", "label": "Phone", "required": False},
                {"name": "message", "type": "textarea", "label": "Message", "required": True},
            ]
        elif form_type == "inquiry":
            fields = [
                {"name": "name", "type": "text", "label": "Name", "required": True},
                {"name": "email", "type": "email", "label": "Email", "required": True},
                {"name": "company", "type": "text", "label": "Company", "required": True},
                {"name": "phone", "type": "tel", "label": "Phone", "required": False},
                {"name": "message", "type": "textarea", "label": "Requirements", "required": True},
            ]
        elif form_type == "subscribe":
            fields = [
                {"name": "email", "type": "email", "label": "Email", "required": True},
                {"name": "name", "type": "text", "label": "Name", "required": False},
            ]
        elif form_type == "feedback":
            fields = [
                {"name": "name", "type": "text", "label": "Name", "required": True},
                {"name": "email", "type": "email", "label": "Email", "required": True},
                {"name": "rating", "type": "select", "label": "Rating", "required": True, "options": ["1", "2", "3", "4", "5"]},
                {"name": "message", "type": "textarea", "label": "Feedback", "required": True},
            ]

        result = fe.register_form(form_type, name, fields)
        emit(ctx, result)

    @group.command(name="list", help="List forms")
    @click.pass_obj
    def list_(ctx):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        forms = fe.list_forms()
        emit(ctx, {"forms": forms, "total": len(forms)})

    @group.command(name="show", help="Show form details")
    @click.option("--id", "form_id", required=True)
    @click.pass_obj
    def show(ctx, form_id):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        form = fe.get_form(form_id)
        if form:
            emit(ctx, form)
        else:
            emit(ctx, {"error": "Form not found"})

    @group.command(name="submit", help="Submit form")
    @click.option("--type", "form_type", required=True, type=click.Choice(["contact", "inquiry", "subscribe", "feedback"]))
    @click.option("--name", default=None)
    @click.option("--email", default=None)
    @click.option("--phone", default=None)
    @click.option("--company", default=None)
    @click.option("--message", default=None)
    @click.option("--rating", default=None)
    @click.pass_obj
    def submit(ctx, form_type, name, email, phone, company, message, rating):
        require_site(ctx)
        fe = FormEngine(ctx.site)

        data = {}
        if name:
            data["name"] = name
        if email:
            data["email"] = email
        if phone:
            data["phone"] = phone
        if company:
            data["company"] = company
        if message:
            data["message"] = message
        if rating:
            data["rating"] = rating

        result = fe.submit(form_type, data)
        emit(ctx, result)

    @group.command(name="submissions", help="List submissions")
    @click.option("--type", "form_type", type=click.Choice(["contact", "inquiry", "subscribe", "feedback"]))
    @click.option("--status", type=click.Choice(["pending", "processed", "resolved"]))
    @click.pass_obj
    def submissions(ctx, form_type, status):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        results = fe.list_submissions(form_type=form_type, status=status)
        emit(ctx, {"submissions": results, "total": len(results)})

    @group.command(name="submission", help="Show submission details")
    @click.option("--id", "submission_id", required=True)
    @click.pass_obj
    def submission(ctx, submission_id):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        sub = fe.get_submission(submission_id)
        if sub:
            emit(ctx, sub)
        else:
            emit(ctx, {"error": "Submission not found"})

    @group.command(name="update", help="Update submission status")
    @click.option("--id", "submission_id", required=True)
    @click.option("--status", type=click.Choice(["pending", "processed", "resolved"]))
    @click.pass_obj
    def update(ctx, submission_id, status):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        result = fe.update_submission(submission_id, {"status": status})
        emit(ctx, result)

    @group.command(name="delete", help="Delete submission")
    @click.option("--id", "submission_id", required=True)
    @click.pass_obj
    def delete(ctx, submission_id):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        result = fe.delete_submission(submission_id)
        emit(ctx, result)

    @group.command(name="export", help="Export submissions")
    @click.option("--type", "form_type", type=click.Choice(["contact", "inquiry", "subscribe", "feedback"]))
    @click.option("--format", default="json", type=click.Choice(["json", "csv"]))
    @click.pass_obj
    def export(ctx, form_type, format):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        data = fe.export_submissions(form_type=form_type, format=format)
        emit(ctx, {"format": format, "data": data, "length": len(data)})

    @group.command(name="stats", help="Form statistics")
    @click.pass_obj
    def stats(ctx):
        require_site(ctx)
        fe = FormEngine(ctx.site)
        stats = fe.stats()
        emit(ctx, stats)

    @group.command(name="validate", help="Validate form data")
    @click.option("--type", "form_type", required=True, type=click.Choice(["contact", "inquiry", "subscribe", "feedback"]))
    @click.option("--name", default=None)
    @click.option("--email", default=None)
    @click.option("--phone", default=None)
    @click.option("--company", default=None)
    @click.pass_obj
    def validate_cmd(ctx, form_type, name, email, phone, company):
        require_site(ctx)
        fe = FormEngine(ctx.site)

        data = {}
        if name:
            data["name"] = name
        if email:
            data["email"] = email
        if phone:
            data["phone"] = phone
        if company:
            data["company"] = company

        result = fe.validate(form_type, data)
        emit(ctx, result)