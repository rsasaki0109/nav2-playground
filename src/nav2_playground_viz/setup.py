from setuptools import find_packages, setup

package_name = "nav2_playground_viz"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
    ],
    install_requires=["setuptools"],
    tests_require=["pytest"],
    zip_safe=True,
    maintainer="nav2-playground maintainers",
    maintainer_email="maintainers@example.com",
    description="Offline visualization helpers for nav2-playground result artifacts.",
    license="Apache-2.0",
)
