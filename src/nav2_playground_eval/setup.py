from setuptools import find_packages, setup

package_name = "nav2_playground_eval"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
    ],
    install_requires=["setuptools", "PyYAML"],
    tests_require=["pytest"],
    zip_safe=True,
    maintainer="nav2-playground maintainers",
    maintainer_email="maintainers@example.com",
    description="Benchmark runner and report generator for nav2-playground.",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "nav2pg = nav2_playground_eval.cli:main",
        ],
    },
)
