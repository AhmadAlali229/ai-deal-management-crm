from django.views.generic import TemplateView


class EmailGeneratorPageView(TemplateView):
    template_name = "services/email_generator/email_generator.html"


class ProposalGeneratorPageView(TemplateView):
    template_name = "services/proposal_generator/proposal_generator.html"