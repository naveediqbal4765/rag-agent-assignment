"""Who is asking. A real app gets this from a login. Here you pick a person on
the page, so that you can try out what each of them may see."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Employee:
    id: str
    name: str
    job: str
    grade: str
    site: str
    years: int  # full years of service
    role: str = "employee"  # or "manager" or "hr"

    def details(self) -> str:
        return (
            f"Name: {self.name}. Job: {self.job}. Grade: {self.grade}. "
            f"Site: {self.site}. Full years of service: {self.years}. "
            "Permanent, probation passed."
        )


EMPLOYEES = {
    person.id: person
    for person in [
        Employee("sana", "Sana", "Customer service officer", "G4", "Lahore", 2),
        Employee("bilal", "Bilal", "Port warehouse packer", "G2", "Karachi", 6),
        Employee("farah", "Farah", "Senior accounts officer", "G5", "Faisalabad", 3),
        Employee("omar", "Omar", "Operations manager", "G7", "Lahore", 11, "manager"),
        Employee("nadia", "Nadia", "Senior HR officer", "G6", "Islamabad", 4, "hr"),
    ]
}
