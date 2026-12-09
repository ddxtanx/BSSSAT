"""
This module defines the Ext class which serves as the interface to
interact with the entire cohomology of the C-motivic Steenrod Algebra
all at once. It provides methods to retrieve various kinds of elements
in the Ext algebra that should be useful for the creation of SAT constraints.
In addition, it should also provide methods to assert and to retrieve
known differentials that will be used to bootstrap the SAT solver.
"""

from collections import defaultdict
import logging
import re
from sat_solver.ext_class import Undefined
from sat_solver.ext_class import ZeroClass
from sat_solver.ext_class import ExtClass
from sat_solver.differential import Differential
from sat_solver.E1_csv_parser import BasisElement, E1CsvParser

class UnknownProductError(KeyError):
    pass

class OffChartProductError(UnknownProductError):
    """The product exists but lies past max_N, so it has no ExtClass."""
    pass

class Ext:
    """
    This class represents useful pieces of information contained in the cohomology of the C-motivic Steenrod algebra.
    """

    class_dct: dict[tuple[int, int, int], set[ExtClass]]
    known_differentials: set[Differential]
    product_table: dict[tuple[str, str], list[BasisElement]]


    def __init__(
        self,
        E1: E1CsvParser | None = None,
        product_filename: str | None = None,
    ):
        self.classes = set()
        self.class_dct = defaultdict(set) # classes, organized as (s,f,w) -> list of classes
        self.degrees_by_N = defaultdict(set) # N -> set of (s,f,w) with nonzero class(es) such that s+f-w = N
        self.known_differentials = set()
        self.E1 = E1
        self.product_table = self.parse_products(product_filename)


        if E1 is not None:
            all_classes = E1.make_all_lin_combs()
            ext_classes = [ExtClass(*x) for x in all_classes]
            self.add_classes(ext_classes)

    @property
    def chow_zero_generators(self) -> list[str]:
        """
        Base names of the product table's left factors in Chow degree 0
        (s + f - 2w = 0), e.g. h1, h2, h3. These are rho-periodic: they are
        never the source or target of a differential, so d_r(a x) = a d_r(x)
        for every such a. They are not on the chart and have no ExtClass.
        """
        names = set()
        for left_name, _ in self.product_table:
            meta = self._class_metadata(left_name)
            if meta is None or left_name == "{0-0}":
                continue
            s, f, w = meta["stem"], meta["Adams filtration"], meta["weight"]
            if s + f - 2 * w == 0:
                names.add(left_name)
        return sorted(names)

    def _class_metadata(self, base_name: str) -> BasisElement | None:
        """The CSV row (degree, tau-torsion) for a base class, on the chart or not."""
        if not hasattr(self, "_metadata_by_name"):
            self._metadata_by_name = {
                element["name"]: element for element in self.E1.all_csv_classes
            }
        return self._metadata_by_name.get(base_name)

    @property
    def max_differential_r(self) -> int:
       return 2 * self.E1.max_N

#
    def add_class(self, ext_class: ExtClass) -> None:
        """
        This method adds an ExtClass to the Ext algebra.

        Args:
            ext_class (ExtClass): The ExtClass to add to the Ext algebra.
        """
        s, f, w = ext_class.get_classdegree()

        self.class_dct[(s, f, w)].add(ext_class)
        self.degrees_by_N[s + f - w].add((s, f, w))


#generalize previous function.
    def add_classes(self, ext_classes: list[ExtClass]) -> None:
        """
        This method adds a list of ExtClasses to the Ext algebra.

        Args:
            ext_classes (list[ExtClass]): The list of ExtClasses to add to the Ext algebra.
        """
        for ext_class in ext_classes:
            self.add_class(ext_class)


    def get_classes(self) -> set[ExtClass]:
        if self.classes != set():
            return self.classes
        classes = set()
        for _, class_set in self.class_dct.items():
            classes |= class_set
        self.classes = classes
        return classes



    def get_nonzero_classes_in_tridegree(
        self, tridegree: tuple[int, int, int]
    ) -> list[ExtClass]:
        """
        This method returns a list of ExtClasses in a given tridegree (s, f, w).

        Args:
            tridegree (tuple[int, int, int]): The tridegree (s, f, w) of the ExtClasses to retrieve.

        Returns:
            list[ExtClass]: A list of all the ExtClasses in the given tridegree.
        """
        s, f, w = tridegree
        if (s, f, w) in self.class_dct:
            return list(self.class_dct[(s, f, w)])
        else:
            return []



    def multiply_classes(
        self,
        left: ExtClass,
        right: ExtClass,
        ) -> ExtClass:
        """
        Multiply two ExtClass objects.

        self.product_table has pairs of base names as keys and
        ExtClass objects as values.

        Multiplication is extended over sums using bilinearity.

        If any component product required by bilinearity is not
        present in self.product_table, the entire multiplication is aborted by raising KeyError.
        """
        if self.E1 is None:
            raise ValueError(
                "Ext multiplication requires an E1CsvParser object"
            )

        if left == Undefined or right == Undefined:
            return Undefined

        if left == ZeroClass or right == ZeroClass:
            return ZeroClass

        left_degree = left.get_classdegree()
        right_degree = right.get_classdegree()

        product_degree = tuple(
            left_coordinate + right_coordinate
            for left_coordinate, right_coordinate
            in zip(left_degree, right_degree)
        )

        left_basis = self.E1.sfw_dict.get(left_degree)
        right_basis = self.E1.sfw_dict.get(right_degree)

        # Check that both input degrees have E1 bases.
        if left_basis is None:
            raise ValueError(
                f"No E1 basis found in degree {left_degree}"
            )

        if right_basis is None:
            raise ValueError(
                f"No E1 basis found in degree {right_degree}"
            )

        left_vector = left.get_vector()
        right_vector = right.get_vector()

        if len(left_vector) != len(left_basis):
            raise ValueError(
                f"Left vector has length {len(left_vector)}, "
                f"but degree {left_degree} has "
                f"{len(left_basis)} basis elements"
            )

        if len(right_vector) != len(right_basis):
            raise ValueError(
                f"Right vector has length {len(right_vector)}, "
                f"but degree {right_degree} has "
                f"{len(right_basis)} basis elements"
            )

        left_terms = [
            (element["base_name"], element["taupower"])
            for element, coefficient in zip(left_basis, left_vector)
            if coefficient
        ]
        right_terms = [
            (element["base_name"], element["taupower"])
            for element, coefficient in zip(right_basis, right_vector)
            if coefficient
        ]
        return self._multiply_terms(left_terms, right_terms, product_degree)

    def multiply_by_base_class(
        self,
        base_name: str,
        right: ExtClass,
        ) -> ExtClass:
        """
        Multiply a bare class, given by its base name with no tau power
        (e.g. "{1-1}" = h1), by a chart class. The bare class need not be on
        the chart, so this works for the Chow-degree-0 classes h1, h2, ...

        Raises UnknownProductError / OffChartProductError like multiply_classes.
        """
        if right == Undefined:
            return Undefined
        if right == ZeroClass:
            return ZeroClass

        meta = self._class_metadata(base_name)
        if meta is None:
            raise UnknownProductError(f"No CSV row for {base_name}")

        right_degree = right.get_classdegree()
        product_degree = (
            right_degree[0] + meta["stem"],
            right_degree[1] + meta["Adams filtration"],
            right_degree[2] + meta["weight"],
        )

        right_basis = self.E1.sfw_dict.get(right_degree)
        right_vector = right.get_vector()
        if right_basis is None or len(right_vector) != len(right_basis):
            raise ValueError(f"{right} does not match the E1 basis in its degree")

        right_terms = [
            (element["base_name"], element["taupower"])
            for element, coefficient in zip(right_basis, right_vector)
            if coefficient
        ]
        return self._multiply_terms([(base_name, 0)], right_terms, product_degree)

    def _base_product(
        self,
        left_base_name: str,
        right_base_name: str,
        ) -> list[BasisElement]:
        """
        Product of two bare classes as a list of terms (a sum; empty = 0).
        {0-0} is the unit. Either order may be stored in the table.
        """
        if left_base_name == "{0-0}":
            return [{"base_name": right_base_name, "taupower": 0}]
        if right_base_name == "{0-0}":
            return [{"base_name": left_base_name, "taupower": 0}]
        if (left_base_name, right_base_name) in self.product_table:
            return self.product_table[(left_base_name, right_base_name)]
        if (right_base_name, left_base_name) in self.product_table:
            return self.product_table[(right_base_name, left_base_name)]
        raise UnknownProductError(
            "Product table does not contain "
            f"{left_base_name} * {right_base_name}"
        )

    def _multiply_terms(
        self,
        left_terms: list[tuple[str, int]],
        right_terms: list[tuple[str, int]],
        product_degree: tuple[int, int, int],
        ) -> ExtClass:
        """
        Multiply two sums of terms tau^k X, each given as (base name of X, k),
        and return the result as an ExtClass in product_degree.

        Bare products come from the table; the tau powers of both factors are
        added to each resulting term before it is looked up in the product
        degree. A term missing there is past its tau-torsion, hence zero.
        """
        s, f, w = product_degree
        if s + f - w > self.E1.max_N:
            raise OffChartProductError(
                f"Product degree {product_degree} has N > max_N"
            )

        product_basis = self.E1.sfw_dict.get(product_degree, [])

        # Index basis elements using their mathematical data,
        # rather than their formatted names.
        product_indices = {
            (element["base_name"], element["taupower"]): index
            for index, element in enumerate(product_basis)
        }

        # Start with the zero vector in the product degree.
        result_vector = [False] * len(product_basis)

        # Apply bilinearity.
        for left_base_name, left_taupower in left_terms:
            for right_base_name, right_taupower in right_terms:
                # If any component product is unknown, so is the whole
                # product; _base_product raises before anything is returned.
                base_product = self._base_product(left_base_name, right_base_name)

                for base_product_term in base_product:
                    # The product term may already have a tau
                    # power, so include all three exponents.
                    total_taupower = (
                        left_taupower
                        + right_taupower
                        + base_product_term["taupower"]
                    )
                    result_index = product_indices.get(
                        (base_product_term["base_name"], total_taupower)
                    )
                    if result_index is None:
                        # This tau multiple is absent from the
                        # product basis, because it is killed by
                        # tau-torsion.
                        continue

                    # Addition is over F_2.
                    result_vector[result_index] ^= True

        if not any(result_vector):
            return ZeroClass

        return ExtClass(
            product_degree,
            result_vector,
        )


#   The following functions are for finding possible sources and targets of differentials.

    def get_possible_differential_targets(
        self, ext_class: ExtClass, r: int
    ) -> list[ExtClass]:
        """
        This method returns a list of ExtClasses that could potentially be the target of a differential of length r starting from a given ExtClass. Does not return 0 or Undef unless the input is 0 or Undef.

        Args:
            ext_class (ExtClass): The ExtClass from which the differential starts.
            r (int): The length of the differential.

        Returns:
            list[ExtClass]: A list of all the ExtClasses that could potentially be the target of a differential of length r starting from the given ExtClass.
        """
        if ext_class == ZeroClass:
            return [ZeroClass]
        if ext_class == Undefined:
            return [Undefined]
        s, f, w = ext_class.get_classdegree()
        target_s = s + r - 1
        target_f = f + 1
        target_w = w + r

        if (target_s, target_f, target_w) in self.class_dct:
            return list(self.class_dct[(target_s, target_f, target_w)])
        else:
            return []

    def get_possible_nontrivial_differential_sources(
        self, target_class: ExtClass, r: int
    ) -> list[ExtClass]:
        """
        This method returns a list of ExtClasses that could potentially be the source
        of a differential of length r ending at a given ExtClass.

        Args:
            target_class (ExtClass): The ExtClass which is the target of the differential.
            r (int): The length of the differential.

        Returns:
            list[ExtClass]: A list of all the ExtClasses that could potentially be the source
            of a differential of length r ending at the given ExtClass.
        """
        assert target_class != Undefined and target_class != ZeroClass

        s, f, w = target_class.get_classdegree()
        source_s = s - r + 1
        source_f = f - 1
        source_w = w - r

        if (source_s, source_f, source_w) in self.class_dct:
            return list(self.class_dct[(source_s, source_f, source_w)])
        else:
            return []


    def r_with_nonzero_target(self, deg):
        s, f, w = deg
        possible_r = []
        for (target_s, target_f, target_w) in self.degrees_by_N[s + f - w]:
            if target_f == f + 1:
                r = target_w - w
                if r > 0:
                    possible_r.append(r)
        return possible_r

#
    def r_with_nonzero_source(self, deg):
        s, f, w = deg
        possible_r = []
        for (source_s, source_f, source_w) in self.degrees_by_N[s + f - w]:
            if source_f == f - 1:
                r = w - source_w
                if r > 0:
                    possible_r.append(r)
        return possible_r
    
#   functions below are for keeping track of known differentials. 
    
    def add_known_differential(self, diff: Differential) -> None:
        """
        This method adds a known differential to the list of known differentials in the rho-Bockstein spectral sequence.

        Args:
            diff (Differential): The Differential to add to the list of known differentials.
        """
        self.known_differentials.add(diff)

    def add_known_differentials(self, diffs: list[Differential]) -> None:
        """
        This method adds a list of known differentials to the list of known differentials in the rho-Bockstein spectral sequence.

        Args:
            diffs (list[Differential]): The list of Differentials to add to the list of known differentials.
        """
        for diff in diffs:
            self.add_known_differential(diff)


    def get_known_differentials(self) -> list[Differential]:
        """
        This method returns a list of known differentials in the rho-Bockstein spectral sequence.

        Returns:
            list[Differential]: A list of all the known differentials in the rho-Bockstein spectral sequence.
        """
        return list(self.known_differentials)


    def parse_products(
        self, filename: str | None
    ) -> dict[tuple[str, str], list[BasisElement]]:
        """
        Parses valid product-table rows into E1-style basis records.

        Each input pair maps to a list of output records. Output terms with
        unavailable metadata, an incompatible degree, or invalid tau-torsion
        are omitted, and duplicate terms cancel over F_2.
        """
        if filename is None:
            return {}
        if self.E1 is None:
            raise ValueError("E1 data is required to parse product metadata")

        classes_by_name = {
            element["name"]: element
            for element in self.E1.all_csv_classes
        }
        name_pattern = re.compile(r"^\{\d+-\d+\}$")
        term_pattern = re.compile(r"^t\^(\d+)(?:\{(\d+-\d+)\})?$")
        products: dict[tuple[str, str], list[BasisElement]] = {}
        skipped_rows: list[int] = []
        skipped_terms = defaultdict(int)

        with open(filename, encoding="utf-8") as product_file:
            for line_number, line in enumerate(product_file, start=1):
                if not line.strip() or "[PROF]" in line:
                    if "[PROF]" in line:
                        skipped_rows.append(line_number)
                    continue

                fields = line.rstrip("\r\n").split("\t")
                if (
                    len(fields) != 5
                    or fields[1] != "*"
                    or fields[3] != "->"
                    or name_pattern.fullmatch(fields[0]) is None
                    or name_pattern.fullmatch(fields[2]) is None
                ):
                    skipped_rows.append(line_number)
                    continue

                left_name, right_name = fields[0], fields[2]
                result = fields[4].strip()
                if result == "?":
                    skipped_rows.append(line_number)
                    continue
                if left_name not in classes_by_name or right_name not in classes_by_name:
                    skipped_rows.append(line_number)
                    continue

                pair = (left_name, right_name)
                if result == "0":
                    products[pair] = []
                    continue

                result_terms: dict[str, BasisElement] = {}
                for term in result.split("+"):
                    match = term_pattern.fullmatch(term.strip())
                    if match is None:
                        skipped_terms["invalid syntax"] += 1
                        continue

                    taupower = int(match.group(1))
                    base_name = (
                        f"{{{match.group(2)}}}"
                        if match.group(2) is not None
                        else "{0-0}"
                    )
                    basis_element = classes_by_name.get(base_name)
                    if basis_element is None:
                        skipped_terms["missing metadata"] += 1
                        continue

                    degree = (
                        basis_element["stem"],
                        basis_element["Adams filtration"],
                        basis_element["weight"] - taupower,
                    )
                    base_torsion = basis_element["tautorsion"]
                    left = classes_by_name[left_name]
                    right = classes_by_name[right_name]
                    expected_degree = (
                        left["stem"] + right["stem"],
                        left["Adams filtration"] + right["Adams filtration"],
                        left["weight"] + right["weight"],
                    )
                    if degree != expected_degree:
                        skipped_terms["degree mismatch"] += 1
                        continue
                    if base_torsion > 0 and taupower >= base_torsion:
                        skipped_terms["tau-torsion"] += 1
                        continue

                    remaining_torsion = (
                        0
                        if base_torsion == 0
                        else max(base_torsion - taupower, 0)
                    )
                    name = f"tau^{taupower} {base_name}"
                    if name in result_terms:
                        del result_terms[name]
                    else:
                        result_terms[name] = {
                            "name": name,
                            "base_name": base_name,
                            "taupower": taupower,
                            "stem": degree[0],
                            "Adams filtration": degree[1],
                            "weight": degree[2],
                            "tautorsion": remaining_torsion,
                        }

                products[pair] = list(result_terms.values())

        if skipped_rows or sum(skipped_terms.values()):
            logging.warning(
                "Skipped %d malformed or unknown product row(s) and product "
                "terms by reason %s from %s",
                len(skipped_rows),
                dict(skipped_terms),
                filename,
            )
        return products


    def product_basis_length(self, input_pair: tuple[str, str]) -> int:
        """Return the number of surviving basis terms for an input pair."""
        try:
            return len(self.product_table[input_pair])
        except KeyError:
            raise KeyError(
                f"No product-table entry for input pair {input_pair}"
            ) from None


